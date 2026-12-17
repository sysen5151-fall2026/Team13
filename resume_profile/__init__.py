
# Asset: 1.6 Resume / Profile (internal information asset).
# Supports A1, UC.1 and UC.3.
# Stores synthetic candidate profiles inside the system boundary.
# Original sample data is preserved; saved updates are read dynamically.

from __future__ import annotations

from .profile_store import get_all_profiles, get_profile


def list_job_seekers() -> list[dict]:
    """Return id and display name for each stored job seeker."""
    return [
        {
            "job_seeker_id": p["job_seeker_id"],
            "name": p["name"],
        }
        for p in get_all_profiles()
    ]


def get_candidate_profile(job_seeker_id: str) -> dict | None:
    """Return the latest stored profile, or None if unknown."""
    return get_profile(job_seeker_id)
