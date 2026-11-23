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

import llm_model_service

from . import a6_monitor_and_support_platform_operations as a6
from .a1_manage_candidate_and_job_information import get_candidate_and_job_information
from .a2_retrieve_job_listings import retrieve_job_listings
from .a4_process_and_rank_matching_results import filter_supported_matches, process_and_rank_matching_results
from .a5_present_recommendations_and_explanations import present_recommendations_and_explanations
from .prepare_matching_requests import prepare_matching_requests


def get_ranked_recommendations(recommendation_request: dict, listing_feed: str = "standard") -> dict:
    """Run UC.1 end to end and return the recommendations plus a record of every flow."""
    job_seeker_id = str(recommendation_request.get("job_seeker_id", "")).strip()
    candidate_and_job_information = get_candidate_and_job_information(job_seeker_id)    # A1 -> [2]
    current_job_listings = retrieve_job_listings(listing_feed)                           # A2 -> [3], [4]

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

    result["flows"]["5 Structured Matching Request"] = {k: v for k, v in structured.items() if k != "prompt"}
    response = llm_model_service.evaluate_matches(structured)                            # [5] -> [6]
    result["model"] = response["model"]
    result["flows"]["6 Match Scores and Supporting Evidence"] = response["matches"]
    # RM.1 contains a well-formed but unsupported match before it reaches A5.
    checked = filter_supported_matches(response["matches"], structured["jobs"], structured["candidate"])
    quality_status = {
        "risk_id": "R1",
        "rejected_count": checked["rejected_count"],
        "rule": "at least one exact required-skill match",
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
    return result
