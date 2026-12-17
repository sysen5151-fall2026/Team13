"""A0 Provide Explainable Job and Candidate Recommendations - UC.1 orchestration.

Asset: 1.1 AI Job Matching Platform. Implements UC.1 "Job Seeker Obtains Ranked Job
Recommendations" by calling the first-level functions in the order of the UC.1 trace:

    [1] Recommendation Request          Job Seeker -> A3
    [2] Candidate and Job Information   A1 -> A3
    [3] Job Listing Request             A2 -> Job Posting Source
    [4] Current Job Listings            A2 -> A3
    [5] Structured Matching Request     A3 -> LLM / AI Model Service
    [6] Match Scores and Evidence       LLM / AI Model Service -> A4
    [6.1] Ranked Matches and Evidence   A4 -> A5
    [7] Ranked Job Recommendations      A5 -> Job Seeker
"""

from __future__ import annotations

import os

import llm_model_service

from . import a6_monitor_and_support_platform_operations as a6
from .a1_manage_candidate_and_job_information import get_candidate_and_job_information
from .a2_retrieve_job_listings import retrieve_job_listings
from .a4_process_and_rank_matching_results import filter_supported_matches, process_and_rank_matching_results
from .a5_present_recommendations_and_explanations import present_recommendations_and_explanations
from .prepare_matching_requests import prepare_matching_requests
from .batched_recommendations import get_batched_recommendations


def get_ranked_recommendations(
    recommendation_request: dict,
    listing_feed: str = "standard",
) -> dict:
    """Run UC.1 with the appropriate recommendation workflow."""

    dataset = os.environ.get(
        "MATCHING_DATASET", "standard"
    ).strip().lower()

    # Resolve the effective feed before retrieval so the
    # reported data source reflects the actual dataset.
    effective_feed = listing_feed

    if (
        dataset == "expanded"
        and listing_feed == "standard"
    ):
        effective_feed = "expanded"

    job_seeker_id = str(
        recommendation_request.get("job_seeker_id", "")
    ).strip()

    candidate_and_job_information = (
        get_candidate_and_job_information(job_seeker_id)
    )

    current_job_listings = retrieve_job_listings(
        effective_feed
    )

    # Expanded product workflow:
    # bounded scoring batches followed by global ranking.
    if effective_feed == "expanded":
        return get_batched_recommendations(
            recommendation_request,
            candidate_and_job_information,
            current_job_listings,
            listing_feed=effective_feed,
        )

    # Standard and Extended Recovery workflows continue
    # through the original single-request implementation.


    attempts = []
    a3 = prepare_matching_requests(recommendation_request, candidate_and_job_information, current_job_listings)
    a6.record_status(a3["matching_request_status"])
    attempts.append({"recovery_instructions": None, **a3})

    # A6 -> Recovery Instructions -> A3.5 -> A3.3, at most one recovery attempt.
    last = a3["matching_request_status"][-1]
    recovery = a6.recovery_instructions_for(last)
    if a3["structured_matching_request"] is None and recovery:
        retry_request = {**recommendation_request, "request_id": last["request_id"]}
        a3 = prepare_matching_requests(retry_request, candidate_and_job_information, current_job_listings, recovery)
        a6.record_status(a3["matching_request_status"])
        attempts.append({"recovery_instructions": recovery, **a3})

    result = {
        "request_id": a3["matching_request_status"][-1]["request_id"],
        "a3_attempts": attempts,
        "flows": {
            "1 Recommendation Request": recommendation_request,
            "3 Job Listing Request": {"feed": listing_feed},
            "4 Current Job Listings": f"{len(current_job_listings)} listings",
        },
        "recommendations": [],
        "model": None,
    }
    structured = a3["structured_matching_request"]
    if structured is None:
        result["error"] = a3["matching_request_status"][-1]
        return result

    
    result["flows"]["5 Structured Matching Request"] = {
        k: v for k, v in structured.items()
        if k != "prompt"
    }

    # Filtering summary: distinguish user-defined eligibility
    # constraints from scoring and quality-control decisions.
    assembled = a3["internal_flows"]["4.1 Assembled Matching Information"]
    validated = a3["internal_flows"]["1.1 Validated Recommendation Request"]

    total_jobs = len(current_job_listings)
    eligible_jobs = len(assembled["jobs"])
    submitted_jobs = len(structured["jobs"])

    result["filtering_summary"] = {
        "total_jobs": total_jobs,
        "eligible_jobs": eligible_jobs,
        "excluded_by_filters": total_jobs - eligible_jobs,
        "submitted_jobs": submitted_jobs,
        "not_submitted_jobs": eligible_jobs - submitted_jobs,
        "strict_role": validated.get("strict_role", False),
        "strict_location": validated.get("strict_location", False),
        "effective_preferences": assembled["preferences"],
    }

    # A valid search may produce no eligible positions.
    # Preserve the A3 trace but skip unnecessary X.4 evaluation.
    if eligible_jobs == 0:
        result["model"] = None
        result["evaluation_skipped"] = True
        result["empty_reason"] = "no_eligible_jobs"
        result["message"] = (
            "No jobs satisfy your current strict filters. "
            "Try broadening your preferred role or location."
        )

        result["flows"]["6 Match Scores and Supporting Evidence"] = []
        result["flows"]["6.1 Ranked Matches and Supporting Evidence"] = []

        result["matching_quality"] = {
            "risk_id": "R1",
            "rejected_count": 0,
            "rule": "skill overlap and score within the skill-coverage ceiling",
            "evaluated": False,
        }

        a6.record_status([{
            "request_id": result["request_id"],
            "stage": "A0 eligibility check",
            "state": "completed",
            "eligible_jobs": 0,
            "evaluation_skipped": True,
        }])

        return result

    response = llm_model_service.evaluate_matches(structured)  # [5] -> [6]
    result["model"] = response["model"]
    result["flows"]["6 Match Scores and Supporting Evidence"] = response["matches"]
    # RM.1 contains a well-formed but unsupported match before it reaches A5.
    checked = filter_supported_matches(response["matches"], structured["jobs"], structured["candidate"])
    quality_status = {
        "risk_id": "R1",
        "rejected_count": checked["rejected_count"],
        "rule": "skill overlap and score within the skill-coverage ceiling",
    }
    result["matching_quality"] = quality_status
    # A6 receives counts and request identity. Profile and generated evidence stay out of this record.
    a6.record_status([{
        "request_id": result["request_id"],
        "stage": "A4 match support guardrail",
        "state": "completed",
        **quality_status,
    }])
    max_results = a3["internal_flows"]["4.1 Assembled Matching Information"]["max_results"]
    ranked = process_and_rank_matching_results(checked["matches"], structured["jobs"], max_results)  # A4 -> [6.1]
    result["flows"]["6.1 Ranked Matches and Supporting Evidence"] = ranked
    
    result["recommendations"] = present_recommendations_and_explanations(ranked)          # A5 -> [7]

    result["evaluation_skipped"] = False

    if not result["recommendations"]:
        result["empty_reason"] = "no_recommended_matches"
        result["message"] = (
            "Eligible jobs were evaluated, but none met "
            "the recommendation criteria. Try updating your "
            "skills or broadening your search preferences."
        )


    # A5 enhancement: explainable matching and skill-gap analysis.
    # Preserve the original scorer, ranking and RM.1 quality guardrail.
    from job_seeker_interface.match_explanations import build_match_details

    jobs_by_id = {
        job["job_id"]: job
        for job in structured["jobs"]
    }

    for rec in result["recommendations"]:
        job = jobs_by_id.get(rec.get("job_id"))

        if job is not None:
            rec["match_details"] = build_match_details(
                candidate=structured["candidate"],
                job=job,
                score=rec["match_score"],
                model=result["model"],
                include_preferences=True,
            )

    return result

