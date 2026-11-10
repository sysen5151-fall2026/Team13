"""A3 Prepare Matching Requests.

Function ID: A3
Parent:      A0 Provide Explainable Job and Candidate Recommendations
Mechanism:   1.1.3 Matching Request Subsystem (this package)
Inputs:      [1] RecommendationRequest (Job Seeker)
             [2] CandidateAndJobInformation (A1)
             [4] CurrentJobListings (A2)
Controls:    RecoveryInstructions (A6)
Outputs:     [5] StructuredMatchingRequest (LLM / AI Model Service)
             MatchingRequestStatus (A6)
Requirements: system 1.4.3; component MRS.1.x and MRS.2.1.x (docs/traceability.md)

Second-level decomposition (one module per function, one component per module):
    A3.1 receive_recommendation_requests        1.1.3.1 Request Intake Component
    A3.2 assemble_matching_information          1.1.3.2 Matching Data Assembly Component
    A3.3 construct_structured_matching_requests 1.1.3.3 Request Construction Component
    A3.4 report_matching_request_status         1.1.3.4 Status Reporting Component
    A3.5 apply_recovery_instructions            1.1.3.5 Recovery Control Component
"""

from __future__ import annotations

from typing import TypedDict

from .a3_1_receive_recommendation_requests import receive_recommendation_requests
from .a3_2_assemble_matching_information import assemble_matching_information
from .a3_3_construct_structured_matching_requests import (
    MAX_JOBS_PER_REQUEST,
    construct_structured_matching_requests,
)
from .a3_4_report_matching_request_status import report_matching_request_status
from .a3_5_apply_recovery_instructions import apply_recovery_instructions
from .flows import (
    CandidateAndJobInformation,
    CurrentJobListings,
    MatchingRequestError,
    MatchingRequestStatus,
    RecommendationRequest,
    RecoveryInstructions,
    StructuredMatchingRequest,
)


class A3Result(TypedDict):
    structured_matching_request: StructuredMatchingRequest | None   # output [5]
    matching_request_status: list[MatchingRequestStatus]            # output to A6
    internal_flows: dict                                            # [1.1], [4.1], recovery control


def prepare_matching_requests(
    recommendation_request: RecommendationRequest,
    candidate_and_job_information: CandidateAndJobInformation,
    current_job_listings: CurrentJobListings,
    recovery_instructions: RecoveryInstructions | None = None,
    max_jobs_per_request: int = MAX_JOBS_PER_REQUEST,
) -> A3Result:
    """Run A3.1 -> A3.2 -> A3.3, with A3.4 reporting status and A3.5 applying any recovery control."""
    statuses: list[MatchingRequestStatus] = []
    flows: dict = {}
    request_id = recommendation_request.get("request_id", "unassigned") if isinstance(recommendation_request, dict) else "unassigned"
    stage = "A3.1 receive"
    try:
        validated = receive_recommendation_requests(recommendation_request)              # A3.1
        request_id = validated["request_id"]
        flows["1.1 Validated Recommendation Request"] = validated
        statuses.append(report_matching_request_status(request_id, stage, "completed"))  # A3.4

        stage = "A3.2 assemble"
        assembled = assemble_matching_information(                                       # A3.2
            validated, candidate_and_job_information, current_job_listings
        )
        flows["4.1 Assembled Matching Information"] = assembled
        statuses.append(report_matching_request_status(request_id, stage, "completed"))  # A3.4

        control = apply_recovery_instructions(recovery_instructions, request_id)         # A3.5
        if control:
            flows["Recovery Execution Control"] = control
            statuses.append(report_matching_request_status(request_id, "A3.5 recovery", "completed"))
            if control["action"] == "cancel":
                raise MatchingRequestError("A3.5 recovery", "cancelled", "request cancelled by recovery instruction")

        stage = "A3.3 construct"
        structured = construct_structured_matching_requests(                             # A3.3
            assembled, control, max_jobs_per_request
        )
        statuses.append(report_matching_request_status(request_id, stage, "completed"))  # A3.4
        return {"structured_matching_request": structured, "matching_request_status": statuses, "internal_flows": flows}

    except MatchingRequestError as error:
        statuses.append(report_matching_request_status(                                   # A3.4
            request_id, error.stage, "failed", error.failure_category, error.detail
        ))
        return {"structured_matching_request": None, "matching_request_status": statuses, "internal_flows": flows}


__all__ = [
    "prepare_matching_requests",
    "receive_recommendation_requests",
    "assemble_matching_information",
    "construct_structured_matching_requests",
    "report_matching_request_status",
    "apply_recovery_instructions",
    "MatchingRequestError",
]
