"""A3.4 Report Matching Request Status.

Function ID: A3.4
Parent:      A3 Prepare Matching Requests
Mechanism:   1.1.3.4 Status Reporting Component
Inputs:      MatchingRequestStatus information from A3.3 (request id, stage, state)
Outputs:     MatchingRequestStatus -> A6 Monitor and Support Platform Operations
Requirements: MRS.1.2.2, MRS.1.4.4, MRS.2.1.2
"""

from __future__ import annotations

from .flows import MatchingRequestStatus, State

FAILURE_CATEGORIES = {
    "invalid_request",
    "unauthorized_profile",
    "no_current_listings",
    "request_too_large",
    "cancelled",
}


def report_matching_request_status(
    request_id: str,
    stage: str,
    state: State,
    failure_category: str | None = None,
    detail: str | None = None,
) -> MatchingRequestStatus:
    """Produce the status record that identifies the request, its preparation stage and its state."""
    if state not in ("in_progress", "completed", "failed"):
        raise ValueError(f"unknown state {state!r}")
    status: MatchingRequestStatus = {"request_id": request_id, "stage": stage, "state": state}
    if state == "failed":
        # MRS.2.1.2: every failure status carries a category that A6 can act on.
        status["failure_category"] = failure_category if failure_category in FAILURE_CATEGORIES else "unclassified"
    if detail:
        status["detail"] = detail
    return status
