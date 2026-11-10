"""A3.5 Apply Recovery Instructions.

Function ID: A3.5
Parent:      A3 Prepare Matching Requests
Mechanism:   1.1.3.5 Recovery Control Component
Controls:    RecoveryInstructions (from A6)
Outputs:     RecoveryExecutionControl -> A3.3 (control)
Requirements: MRS.1.1.4, MRS.1.4.5
"""

from __future__ import annotations

from .flows import RecoveryExecutionControl, RecoveryInstructions

VALID_ACTIONS = {"rebuild_with_job_limit", "cancel"}


def apply_recovery_instructions(
    recovery_instructions: RecoveryInstructions | None,
    request_id: str,
) -> RecoveryExecutionControl | None:
    """Turn a valid recovery instruction for this request into a control for A3.3.

    Instructions for a different request, or with an unknown action, are ignored (MRS.1.4.5).
    """
    if not recovery_instructions:
        return None
    if recovery_instructions.get("request_id") != request_id:
        return None
    if recovery_instructions.get("action") not in VALID_ACTIONS:
        return None
    control: RecoveryExecutionControl = {"request_id": request_id, "action": recovery_instructions["action"]}
    if "max_jobs" in recovery_instructions:
        control["max_jobs"] = int(recovery_instructions["max_jobs"])
    return control
