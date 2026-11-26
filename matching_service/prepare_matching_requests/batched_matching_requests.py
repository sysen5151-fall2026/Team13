
"""Batched A3 request preparation for the expanded demo dataset.

Reuses A3.1, A3.2, A3.3 and A3.4.
Preserves the original single-request and recovery workflows.

Each structured request respects the existing AI request size limit.
All eligible jobs are partitioned without truncation.
"""

from __future__ import annotations

from .a3_1_receive_recommendation_requests import (
    receive_recommendation_requests,
)
from .a3_2_assemble_matching_information import (
    assemble_matching_information,
)
from .a3_3_construct_structured_matching_requests import (
    MAX_JOBS_PER_REQUEST,
    construct_structured_matching_requests,
)
from .a3_4_report_matching_request_status import (
    report_matching_request_status,
)
from .flows import MatchingRequestError


def prepare_batched_matching_requests(
    recommendation_request: dict,
    candidate_and_job_information: dict,
    current_job_listings: list[dict],
    batch_size: int = MAX_JOBS_PER_REQUEST,
) -> dict:
    """Validate, assemble and partition eligible jobs into AI requests."""

    if (
        type(batch_size) is not int
        or not 1 <= batch_size <= MAX_JOBS_PER_REQUEST
    ):
        raise ValueError(
            f"batch_size must be between 1 and "
            f"{MAX_JOBS_PER_REQUEST}"
        )

    statuses = []
    flows = {}
    batches = []

    request_id = (
        recommendation_request.get("request_id")
        or "unassigned"
        if isinstance(recommendation_request, dict)
        else "unassigned"
    )

    try:
        # A3.1: Validate the parent recommendation request.
        validated = receive_recommendation_requests(
            recommendation_request
        )

        request_id = validated["request_id"]

        flows["1.1 Validated Recommendation Request"] = validated

        statuses.append(
            report_matching_request_status(
                request_id,
                "A3.1 receive",
                "completed",
            )
        )

        # A3.2: Assemble profile information and apply strict filters.
        assembled = assemble_matching_information(
            validated,
            candidate_and_job_information,
            current_job_listings,
        )

        flows["4.1 Assembled Matching Information"] = assembled

        statuses.append(
            report_matching_request_status(
                request_id,
                "A3.2 assemble",
                "completed",
            )
        )

        eligible_jobs = assembled["jobs"]

        # Partition the complete eligible set.
        # No job is discarded to satisfy the request size limit.
        for offset in range(
            0, len(eligible_jobs), batch_size
        ):
            batch_number = offset // batch_size + 1

            batch_id = (
                f"{request_id}-B{batch_number:02d}"
            )

            batch_jobs = eligible_jobs[
                offset:offset + batch_size
            ]

            batch_information = {
                **assembled,
                "request_id": batch_id,
                "jobs": batch_jobs,
            }

            # A3.3: Reuse the original request constructor.
            structured = construct_structured_matching_requests(
                batch_information
            )

            batches.append({
                "batch_id": batch_id,
                "batch_number": batch_number,
                "job_count": len(batch_jobs),
                "job_ids": [
                    job["job_id"] for job in batch_jobs
                ],
                "structured_matching_request": structured,
            })

            statuses.append(
                report_matching_request_status(
                    batch_id,
                    "A3.3 construct",
                    "completed",
                )
            )

        statuses.append(
            report_matching_request_status(
                request_id,
                "A3.3 construct",
                "completed",
            )
        )

        submitted_jobs = sum(
            batch["job_count"] for batch in batches
        )

        return {
            "request_id": request_id,
            "state": "completed",
            "batches": batches,
            "matching_request_status": statuses,
            "internal_flows": flows,
            "batch_summary": {
                "batch_size": batch_size,
                "batch_count": len(batches),
                "total_jobs": len(current_job_listings),
                "eligible_jobs": len(eligible_jobs),
                "excluded_by_filters": (
                    len(current_job_listings)
                    - len(eligible_jobs)
                ),
                "submitted_jobs": submitted_jobs,
                "not_submitted_jobs": (
                    len(eligible_jobs) - submitted_jobs
                ),
            },
        }

    except MatchingRequestError as error:

        statuses.append(
            report_matching_request_status(
                request_id,
                error.stage,
                "failed",
                error.failure_category,
                error.detail,
            )
        )

        return {
            "request_id": request_id,
            "state": "failed",
            "batches": [],
            "matching_request_status": statuses,
            "internal_flows": flows,
            "error": statuses[-1],
        }
