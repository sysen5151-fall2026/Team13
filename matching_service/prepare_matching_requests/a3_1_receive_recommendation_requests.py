"""A3.1 Receive Recommendation Requests.

Function ID: A3.1
Parent:      A3 Prepare Matching Requests
Mechanism:   1.1.3.1 Request Intake Component
Inputs:      [1] RecommendationRequest
Outputs:     [1.1] ValidatedRecommendationRequest -> A3.2
Requirements: MRS.1.1.1, MRS.1.4.1
"""

from __future__ import annotations

import uuid

from .flows import (
    MatchingRequestError,
    RecommendationRequest,
    ValidatedRecommendationRequest,
)

MAX_RESULTS_LIMIT = 10


def receive_recommendation_requests(
    recommendation_request: RecommendationRequest,
) -> ValidatedRecommendationRequest:
    """Validate recommendation requests and optional strict filters."""

    if not isinstance(recommendation_request, dict):
        raise MatchingRequestError(
            "A3.1 receive",
            "invalid_request",
            "request must be an object",
        )

    job_seeker_id = str(
        recommendation_request.get("job_seeker_id", "")
    ).strip()

    if not job_seeker_id:
        raise MatchingRequestError(
            "A3.1 receive",
            "invalid_request",
            "job_seeker_id is required",
        )

    max_results = recommendation_request.get("max_results", 3)

    if (
        not isinstance(max_results, int)
        or isinstance(max_results, bool)
        or not 1 <= max_results <= MAX_RESULTS_LIMIT
    ):
        raise MatchingRequestError(
            "A3.1 receive",
            "invalid_request",
            f"max_results must be an integer from 1 to {MAX_RESULTS_LIMIT}",
        )

    validated = {
        "request_id": recommendation_request.get("request_id")
        or f"REQ-{uuid.uuid4().hex[:8].upper()}",
        "job_seeker_id": job_seeker_id,
        "max_results": max_results,
        "preferred_role": str(
            recommendation_request.get("preferred_role", "")
        ).strip(),
        "preferred_location": str(
            recommendation_request.get("preferred_location", "")
        ).strip(),
    }

    # Optional strict filters.
    # Preserve the original response shape for legacy requests.
    for field in ("strict_role", "strict_location"):
        if field not in recommendation_request:
            continue

        value = recommendation_request[field]

        if type(value) is not bool:
            raise MatchingRequestError(
                "A3.1 receive",
                "invalid_request",
                f"{field} must be a boolean",
            )

        validated[field] = value

    return validated
