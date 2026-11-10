"""A1 Manage Candidate and Job Information.

Function ID: A1
Mechanism:   1.1.1 Profile Data Subsystem
Inputs:      Candidate Profiles and Job Preferences (Resume / Profile store)
Controls:    Access and Data-Handling Policies
Outputs:     [2] Candidate and Job Information -> A3
             Data Access and Handling Records -> A6
Requirements: system 1.4.1
"""

from __future__ import annotations

import resume_profile
from . import a6_monitor_and_support_platform_operations as a6


def get_candidate_and_job_information(job_seeker_id: str) -> dict:
    """Read the requesting seeker's profile and release it only for that seeker's request."""
    profile = resume_profile.get_candidate_profile(job_seeker_id) or {}
    a6.record_data_access(job_seeker_id, purpose="matching request", fields=sorted(profile))
    return {"candidate_profile": profile, "authorized_job_seeker_id": job_seeker_id}
