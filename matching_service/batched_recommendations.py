
"""Expanded-dataset recommendation orchestration.

Reuses A3 request construction, X.4 model scoring, RM.1,
A4 ranking, A5 explanations and A6 status monitoring.

All eligible jobs are evaluated in bounded batches before
global ranking. Incomplete evaluation is reported explicitly.
"""

from __future__ import annotations

from time import perf_counter

import llm_model_service

from . import a6_monitor_and_support_platform_operations as a6

from .a4_process_and_rank_matching_results import (
    filter_supported_matches,
    process_and_rank_matching_results,
)

from .a5_present_recommendations_and_explanations import (
    present_recommendations_and_explanations,
)

from .prepare_matching_requests.batched_matching_requests import (
    prepare_batched_matching_requests,
)

from .recommendation_insights import (
    build_recommendation_insights,
)

def get_batched_recommendations(
    recommendation_request: dict,
    candidate_and_job_information: dict,
    current_job_listings: list[dict],
    listing_feed: str = "expanded",
) -> dict:
    """Evaluate all eligible jobs before global Top-K ranking."""

    start = perf_counter()

    prepared = prepare_batched_matching_requests(
        recommendation_request,
        candidate_and_job_information,
        current_job_listings,
    )

    request_id = prepared["request_id"]

    a6.record_status(
        prepared["matching_request_status"]
    )

    result = {
        "request_id": request_id,
        "a3_attempts": [],
        "recommendations": [],
        "model": None,
        "evaluation_skipped": False,
        "flows": {
            "1 Recommendation Request": recommendation_request,
            "3 Job Listing Request": {
                "feed": listing_feed,
            },
            "4 Current Job Listings": (
                f"{len(current_job_listings)} listings"
            ),
        },
    }

    if prepared["state"] != "completed":
        result["error"] = prepared["error"]
        result["evaluation_skipped"] = True
        return result

    assembled = prepared["internal_flows"][
        "4.1 Assembled Matching Information"
    ]

    validated = prepared["internal_flows"][
        "1.1 Validated Recommendation Request"
    ]

    candidate = assembled["candidate"]
    eligible_jobs = assembled["jobs"]

    batches = prepared["batches"]
    summary = prepared["batch_summary"]

    result["filtering_summary"] = {
        "total_jobs": summary["total_jobs"],
        "eligible_jobs": summary["eligible_jobs"],
        "excluded_by_filters": summary["excluded_by_filters"],
        "submitted_jobs": summary["submitted_jobs"],
        "not_submitted_jobs": summary["not_submitted_jobs"],
        "strict_role": validated.get("strict_role", False),
        "strict_location": validated.get("strict_location", False),
        "effective_preferences": assembled["preferences"],
    }

    result["flows"]["5 Structured Matching Request"] = [
        {
            k: v
            for k, v in batch[
                "structured_matching_request"
            ].items()
            if k != "prompt"
        }
        for batch in batches
    ]

    result["batch_summary"] = {
        **summary,
        "attempted_batches": 0,
        "completed_batches": 0,
        "failed_batches": 0,
        "evaluated_jobs": 0,
        "unevaluated_jobs": len(eligible_jobs),
        "coverage_pct": None,
        "evaluation_complete": False,
        "batch_results": [],
    }

    batch_summary = result["batch_summary"]

    result["matching_quality"] = {
        "risk_id": "R1",
        "rejected_count": 0,
        "rule": "skill overlap and score within the skill-coverage ceiling",
        "evaluated": False,
    }

    result["flows"][
        "6 Match Scores and Supporting Evidence"
    ] = []

    result["flows"][
        "6.1 Ranked Matches and Supporting Evidence"
    ] = []

    # Valid empty search: skip model evaluation.
    if not eligible_jobs:

        result["evaluation_skipped"] = True
        result["empty_reason"] = "no_eligible_jobs"

        result["message"] = (
            "No jobs satisfy your current strict filters. "
            "Try broadening your preferred role or location."
        )

        batch_summary["evaluation_complete"] = True

        result["recommendation_insights"] = (
            build_recommendation_insights(
                all_jobs=current_job_listings,
                eligible_jobs=[],
                raw_matches=[],
                supported_matches=[],
                recommendations=[],
                candidate=candidate,
                filtering_summary=result["filtering_summary"],
                ranking_available=True,
            )
        )


        batch_summary["elapsed_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )

        return result

    all_matches = []
    supported_matches = []
    evaluated_ids = set()
    model_by_job = {}
    models_used = set()

    # Evaluate each bounded request independently.
    for batch in batches:

        structured = batch[
            "structured_matching_request"
        ]

        batch_id = batch["batch_id"]

        expected_ids = set(batch["job_ids"])

        batch_start = perf_counter()

        batch_summary["attempted_batches"] += 1

        record = {
            "batch_id": batch_id,
            "batch_number": batch["batch_number"],
            "job_count": batch["job_count"],
            "job_ids": batch["job_ids"],
            "evaluated_jobs": 0,
            "state": "failed",
            "model": None,
            "rejected_count": 0,
        }

        try:

            # X.4: Reuse the existing model service.
            response = llm_model_service.evaluate_matches(
                structured
            )

            model = response["model"]
            matches = response["matches"]

            if not isinstance(model, str) or not model.strip():
                raise ValueError("Invalid model identifier")

            if not isinstance(matches, list):
                raise ValueError("Invalid model response")

            received_ids = set()

            # Validate identity and completeness before ranking.
            for match in matches:

                if not isinstance(match, dict):
                    raise ValueError("Invalid match entry")

                job_id = match.get("job_id")
                score = match.get("score")
                evidence = match.get("evidence")

                if (
                    not isinstance(job_id, str)
                    or job_id not in expected_ids
                ):
                    raise ValueError("Unknown job ID")

                if job_id in received_ids:
                    raise ValueError("Duplicate job score")

                if (
                    type(score) is not int
                    or not 0 <= score <= 100
                ):
                    raise ValueError("Invalid match score")

                if (
                    not isinstance(evidence, str)
                    or not evidence.strip()
                ):
                    raise ValueError("Missing match evidence")

                received_ids.add(job_id)

            if received_ids != expected_ids:
                raise ValueError(
                    "Incomplete batch scoring response"
                )

            # RM.1: Apply the original matching support guardrail.
            checked = filter_supported_matches(
                matches,
                structured["jobs"],
                structured["candidate"],
            )

            # Commit results only after validation and guardrail.
            all_matches.extend(matches)

            supported_matches.extend(
                checked["matches"]
            )

            evaluated_ids.update(received_ids)

            models_used.add(model)

            for job_id in received_ids:
                model_by_job[job_id] = model

            rejected = checked["rejected_count"]

            result["matching_quality"][
                "rejected_count"
            ] += rejected

            result["matching_quality"][
                "evaluated"
            ] = True

            record.update({
                "state": "completed",
                "model": model,
                "evaluated_jobs": len(received_ids),
                "rejected_count": rejected,
            })

            batch_summary["completed_batches"] += 1

        except Exception as error:

            # Fail this batch closed. Do not use incomplete
            # or malformed scores as valid recommendations.
            batch_summary["failed_batches"] += 1

            record["error_type"] = type(error).__name__

        record["elapsed_ms"] = round(
            (perf_counter() - batch_start) * 1000,
            2,
        )

        batch_summary["batch_results"].append(record)

        # A6 receives execution metadata only.
        a6.record_status([{
            "request_id": batch_id,
            "parent_request_id": request_id,
            "stage": "A0 batch evaluation",
            "state": record["state"],
            "job_count": record["job_count"],
            "evaluated_jobs": record["evaluated_jobs"],
            "rejected_count": record["rejected_count"],
            "elapsed_ms": record["elapsed_ms"],
        }])

    # Evaluation coverage is separate from recommendation quality.
    batch_summary["evaluated_jobs"] = len(evaluated_ids)

    batch_summary["unevaluated_jobs"] = (
        len(eligible_jobs) - len(evaluated_ids)
    )

    batch_summary["coverage_pct"] = round(
        100 * len(evaluated_ids) / len(eligible_jobs),
        2,
    )

    batch_summary["evaluation_complete"] = (
        len(evaluated_ids) == len(eligible_jobs)
        and batch_summary["failed_batches"] == 0
    )

    result["flows"][
        "6 Match Scores and Supporting Evidence"
    ] = all_matches

    batch_summary["models_used"] = sorted(models_used)

    if len(models_used) == 1:
        result["model"] = next(iter(models_used))

    elif len(models_used) > 1:
        result["model"] = "mixed"

    # Do not present an incomplete evaluation as a global Top-K.
    if not batch_summary["evaluation_complete"]:

        result["message"] = (
            "Matching evaluation is incomplete. "
            "Please retry to obtain a complete ranking."
        )

        result["evaluation_warning"] = (
            "incomplete_evaluation"
        )

    elif len(models_used) > 1:

        # Different scoring engines may not share a calibrated scale.
        result["message"] = (
            "Different scoring models were used across batches. "
            "A comparable global ranking cannot be guaranteed. "
            "Please retry using a consistent scoring model."
        )

        result["evaluation_warning"] = (
            "mixed_scoring_models"
        )

    else:

        # A4: Global ranking across all supported batch results.
        ranked = process_and_rank_matching_results(
            supported_matches,
            eligible_jobs,
            assembled["max_results"],
        )

        result["flows"][
            "6.1 Ranked Matches and Supporting Evidence"
        ] = ranked

        # A5: Preserve the existing presentation workflow.
        result["recommendations"] = (
            present_recommendations_and_explanations(
                ranked
            )
        )

        from job_seeker_interface.match_explanations import (
            build_match_details,
        )

        jobs_by_id = {
            job["job_id"]: job
            for job in eligible_jobs
        }

        for rec in result["recommendations"]:

            job_id = rec["job_id"]

            rec["match_details"] = build_match_details(
                candidate=candidate,
                job=jobs_by_id[job_id],
                score=rec["match_score"],
                model=model_by_job[job_id],
                include_preferences=True,
            )

        if not result["recommendations"]:

            result["empty_reason"] = (
                "no_recommended_matches"
            )

            result["message"] = (
                "All eligible jobs were evaluated, but "
                "none met the recommendation criteria."
            )

    # Explain the actual outcome of every available job.
    result["recommendation_insights"] = (
        build_recommendation_insights(
            all_jobs=current_job_listings,
            eligible_jobs=eligible_jobs,
            raw_matches=all_matches,
            supported_matches=supported_matches,
            recommendations=result["recommendations"],
            candidate=candidate,
            filtering_summary=result["filtering_summary"],
            ranking_available=(
                batch_summary["evaluation_complete"]
                and not result.get("evaluation_warning")
            ),
            evaluation_warning=result.get(
                "evaluation_warning"
            ),
        )
    )

    batch_summary["elapsed_ms"] = round(
        (perf_counter() - start) * 1000,
        2,
    )

    a6.record_status([{
        "request_id": request_id,
        "stage": "A0 expanded evaluation summary",
        "state": (
            "completed"
            if (
                batch_summary["evaluation_complete"]
                and not result.get("evaluation_warning")
            )
            else "failed"
        ),
        "eligible_jobs": len(eligible_jobs),
        "evaluated_jobs": batch_summary["evaluated_jobs"],
        "coverage_pct": batch_summary["coverage_pct"],
        "completed_batches": batch_summary["completed_batches"],
        "failed_batches": batch_summary["failed_batches"],
        "rejected_count": result["matching_quality"][
            "rejected_count"
        ],
        "elapsed_ms": batch_summary["elapsed_ms"],
    }])

    return result
