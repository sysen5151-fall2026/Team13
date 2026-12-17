"""ICOM data types for A3 Prepare Matching Requests.

Each type is named after an arrow on the second-level IDEF0 of A3 (Figure 7 of
the Chapter 8-9 report). Numbers in brackets are the UC.1 trace numbers.

Boundary ICOMs of A3 (from the first-level IDEF0):
    Input   [1]   RecommendationRequest            from the Job Seeker
    Input   [2]   CandidateAndJobInformation       from A1
    Input   [4]   CurrentJobListings               from A2
    Control       RecoveryInstructions             from A6
    Output  [5]   StructuredMatchingRequest        to the LLM / AI Model Service
    Output        MatchingRequestStatus            to A6
    Mechanism     1.1.3 Matching Request Subsystem (this package)

Internal flows of A3 (second-level IDEF0):
    [1.1] ValidatedRecommendationRequest   A3.1 -> A3.2
    [4.1] AssembledMatchingInformation     A3.2 -> A3.3
          MatchingRequestStatus            A3.3 -> A3.4
          RecoveryExecutionControl         A3.5 -> A3.3 (control)
"""

from __future__ import annotations

from typing import Literal, TypedDict

try:
    from typing import NotRequired          # Python 3.11+
except ImportError:                         # Python 3.9-3.10: annotations are strings, not evaluated
    NotRequired = None

AI_REQUEST_SCHEMA = "ai-request/v1"

Stage = Literal["A3.1 receive", "A3.2 assemble", "A3.3 construct", "A3.5 recovery"]
State = Literal["in_progress", "completed", "failed"]


class RecommendationRequest(TypedDict):          # [1]
    job_seeker_id: str
    request_id: NotRequired[str]
    max_results: NotRequired[int]
    preferred_role: NotRequired[str]
    preferred_location: NotRequired[str]
    strict_role: NotRequired[bool]
    strict_location: NotRequired[bool]



class CandidateProfile(TypedDict):
    job_seeker_id: str
    skills: list[str]
    experience_years: int
    preferences: dict


class CandidateAndJobInformation(TypedDict):     # [2]
    candidate_profile: CandidateProfile
    authorized_job_seeker_id: str


class JobListing(TypedDict):
    job_id: str
    title: str
    company: str
    location: str
    requirements: list[str]
    min_experience_years: int


CurrentJobListings = list[JobListing]           # [4]



class ValidatedRecommendationRequest(TypedDict):  # [1.1]
    request_id: str
    job_seeker_id: str
    max_results: int
    preferred_role: str
    preferred_location: str
    strict_role: NotRequired[bool]
    strict_location: NotRequired[bool]



class AssembledMatchingInformation(TypedDict):  # [4.1]
    request_id: str
    candidate: dict
    jobs: list[JobListing]
    max_results: int
    preferences: dict


class StructuredMatchingRequest(TypedDict):     # [5]
    schema: str
    request_id: str
    task: str
    candidate: dict
    jobs: list[dict]
    response_format: dict
    prompt: str


class MatchingRequestStatus(TypedDict):          # output to A6
    request_id: str
    stage: str
    state: State
    failure_category: NotRequired[str]
    detail: NotRequired[str]


class RecoveryInstructions(TypedDict):           # control from A6
    request_id: str
    action: Literal["rebuild_with_job_limit", "cancel"]
    max_jobs: NotRequired[int]


class RecoveryExecutionControl(TypedDict):       # A3.5 -> A3.3
    request_id: str
    action: str
    max_jobs: NotRequired[int]


class MatchingRequestError(Exception):
    """Raised by a second-level function when it cannot produce its output."""

    def __init__(self, stage: str, failure_category: str, detail: str):
        super().__init__(f"{stage}: {failure_category}: {detail}")
        self.stage = stage
        self.failure_category = failure_category
        self.detail = detail
