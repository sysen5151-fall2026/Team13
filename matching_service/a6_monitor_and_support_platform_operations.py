"""A6 Monitor and Support Platform Operations.

Function ID: A6
Mechanism:   1.1.6 Operations Monitoring Subsystem
Inputs:      Matching Request Status (A3), Matching Processing Status (A4),
             Data Access and Handling Records (A1)
Outputs:     Recovery Instructions -> A3 (control)
             Operational Diagnostics and Recovery Records, Data-Handling Review Information
Requirements: system 1.4.6 (incl. 1.4.6.3)
"""

from __future__ import annotations

from datetime import datetime, timezone
from . import admin

# In-memory records for the demo; a real deployment would persist these.
STATUS_LOG: list[dict] = []
DATA_ACCESS_LOG: list[dict] = []

RECOVERY_PROCEDURES = {
    # failure category from A3.4 -> recovery instruction for A3.5
    "request_too_large": {"action": "rebuild_with_job_limit", "max_jobs": 5},
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def record_status(statuses: list[dict]) -> None:
    for status in statuses:
        STATUS_LOG.append({**status, "received_at": _now()})
        admin.event("status", {k: status[k] for k in ("request_id", "stage", "state", "failure_category") if k in status})


def record_data_access(job_seeker_id: str, purpose: str, fields: list[str]) -> None:
    DATA_ACCESS_LOG.append({"job_seeker_id": job_seeker_id, "purpose": purpose, "fields": fields, "at": _now()})
    admin.event("data_access", {"job_seeker_id": job_seeker_id, "purpose": purpose, "fields": fields})


def recovery_instructions_for(status: dict) -> dict | None:
    """Return Recovery Instructions for a failed status when a recovery procedure applies (1.4.6.3)."""
    if status.get("state") != "failed":
        return None
    procedure = RECOVERY_PROCEDURES.get(status.get("failure_category"))
    if not procedure:
        return None
    return {"request_id": status["request_id"], **procedure}


def status_history(request_id: str) -> list[dict]:
    return [s for s in STATUS_LOG if s["request_id"] == request_id]
