"""A3.2 Assemble Matching Information.

Function ID: A3.2
Parent:      A3 Prepare Matching Requests
Mechanism:   1.1.3.2 Matching Data Assembly Component
Inputs:      [1.1] ValidatedRecommendationRequest (from A3.1)
             [2]   CandidateAndJobInformation (from A1)
             [4]   CurrentJobListings (from A2)
Outputs:     [4.1] AssembledMatchingInformation -> A3.3
Requirements: MRS.1.1.2, MRS.1.1.3, MRS.1.4.2, MRS.2.1.3
"""

from __future__ import annotations

from .flows import (
    AssembledMatchingInformation,
    CandidateAndJobInformation,
    CurrentJobListings,
    MatchingRequestError,
    ValidatedRecommendationRequest,
)

# Only these profile fields may leave the Resume / Profile boundary for matching.
# Name, e-mail, phone and similar personal data are never assembled (MRS.2.1.3).
MATCHING_PROFILE_FIELDS = ("skills", "experience_years", "preferences")
JOB_FIELDS = ("job_id", "title", "company", "location", "requirements", "min_experience_years")


def assemble_matching_information(
    validated_recommendation_request: ValidatedRecommendationRequest,
    candidate_and_job_information: CandidateAndJobInformation,
    current_job_listings: CurrentJobListings,
) -> AssembledMatchingInformation:
    """Combine the validated request with the requesting seeker's profile and the current listings."""
    profile = candidate_and_job_information.get("candidate_profile") or {}
    authorized_id = candidate_and_job_information.get("authorized_job_seeker_id")
    requester = validated_recommendation_request["job_seeker_id"]

    # MRS.1.4.2: only information associated with, and authorized for, this request.
    if authorized_id != requester or profile.get("job_seeker_id") != requester:
        raise MatchingRequestError(
            "A3.2 assemble", "unauthorized_profile", "candidate profile does not belong to the requesting job seeker"
        )
    if not current_job_listings:
        raise MatchingRequestError("A3.2 assemble", "no_current_listings", "no current job listings were received")

    candidate = {field: profile.get(field) for field in MATCHING_PROFILE_FIELDS}
    jobs = [{field: job.get(field) for field in JOB_FIELDS} for job in current_job_listings]

    preferences = dict(candidate.get("preferences") or {})
    if validated_recommendation_request["preferred_role"]:
        preferences["role"] = validated_recommendation_request["preferred_role"]
    if validated_recommendation_request["preferred_location"]:
        preferences["location"] = validated_recommendation_request["preferred_location"]
    candidate["preferences"] = preferences

    # Optional strict filters requested by the job seeker.
    # These filters constrain eligible jobs before X.4 scoring.
    # They do not change the existing matching score formula.

    strict_role = validated_recommendation_request.get(
        "strict_role", False
    )
    strict_location = validated_recommendation_request.get(
        "strict_location", False
    )

    role = (preferences.get("role") or "").strip().lower()
    location = (preferences.get("location") or "").strip().lower()

    if strict_role and not role:
        raise MatchingRequestError(
            "A3.2 assemble",
            "invalid_filter",
            "A preferred role is required for strict role filtering",
        )

    if strict_location and not location:
        raise MatchingRequestError(
            "A3.2 assemble",
            "invalid_filter",
            "A preferred location is required for strict location filtering",
        )

    if strict_role:
        jobs = [
            job for job in jobs
            if role in (job.get("title") or "").lower()
        ]

    if strict_location:
        jobs = [
            job for job in jobs
            if location == (job.get("location") or "").lower()
        ]

    return {
        "request_id": validated_recommendation_request["request_id"],
        "candidate": candidate,
        "jobs": jobs,
        "max_results": validated_recommendation_request["max_results"],
        "preferences": preferences,
    }

