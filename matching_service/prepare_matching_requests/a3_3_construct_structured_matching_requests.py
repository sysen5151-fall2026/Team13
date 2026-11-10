"""A3.3 Construct Structured Matching Requests.

Function ID: A3.3
Parent:      A3 Prepare Matching Requests
Mechanism:   1.1.3.3 Request Construction Component
Inputs:      [4.1] AssembledMatchingInformation (from A3.2)
Controls:    RecoveryExecutionControl (from A3.5, only after a failure)
Outputs:     [5] StructuredMatchingRequest -> LLM / AI Model Service
             MatchingRequestStatus -> A3.4
Requirements: MRS.1.2.1, MRS.1.4.3
"""

from __future__ import annotations

import json

from .flows import (
    AI_REQUEST_SCHEMA,
    AssembledMatchingInformation,
    MatchingRequestError,
    RecoveryExecutionControl,
    StructuredMatchingRequest,
)

# Agreed AI request structure: the model may receive at most this many jobs per request.
MAX_JOBS_PER_REQUEST = 8

RESPONSE_FORMAT = {
    "type": "json",
    "items": {"job_id": "string", "score": "integer 0-100", "evidence": "string"},
}


def _relevance(job: dict, candidate: dict) -> int:
    """Pre-filter score used only during recovery: skill overlap first, then stated preferences."""
    preferences = candidate.get("preferences") or {}
    skills = {s.lower() for s in candidate.get("skills") or []}
    rank = 3 * sum(1 for r in job.get("requirements") or [] if r.lower() in skills)
    if preferences.get("role") and preferences["role"].lower() in job.get("title", "").lower():
        rank += 2
    if preferences.get("location") and preferences["location"].lower() == job.get("location", "").lower():
        rank += 1
    return rank


def construct_structured_matching_requests(
    assembled_matching_information: AssembledMatchingInformation,
    recovery_execution_control: RecoveryExecutionControl | None = None,
    max_jobs_per_request: int = MAX_JOBS_PER_REQUEST,
) -> StructuredMatchingRequest:
    """Build the request sent to the LLM / AI Model Service in the agreed ai-request/v1 structure."""
    info = assembled_matching_information
    jobs = list(info["jobs"])

    if recovery_execution_control and recovery_execution_control.get("action") == "rebuild_with_job_limit":
        # Recovery: keep the jobs most relevant to the seeker so the request fits the agreed size.
        limit = int(recovery_execution_control.get("max_jobs", max_jobs_per_request))
        jobs.sort(key=lambda job: _relevance(job, info["candidate"]), reverse=True)
        jobs = jobs[:limit]

    if len(jobs) > max_jobs_per_request:
        raise MatchingRequestError(
            "A3.3 construct",
            "request_too_large",
            f"{len(jobs)} jobs exceed the agreed limit of {max_jobs_per_request} per AI request",
        )

    task = (
        "Score how well the candidate fits each job from 0 to 100 and give one sentence of evidence "
        "that names matched and missing skills."
    )
    prompt = (
        f"{task}\nReturn only JSON: a list of objects with keys job_id, score, evidence.\n"
        f"CANDIDATE: {json.dumps(info['candidate'])}\nJOBS: {json.dumps(jobs)}"
    )
    return {
        "schema": AI_REQUEST_SCHEMA,
        "request_id": info["request_id"],
        "task": task,
        "candidate": info["candidate"],
        "jobs": jobs,
        "response_format": RESPONSE_FORMAT,
        "prompt": prompt,
    }
