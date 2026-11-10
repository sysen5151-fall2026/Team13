# Asset: 1.6 Resume / Profile (internal information asset). UC.1 steps 3-4.
# Stores candidate profiles inside the system boundary. Sample data only.

from __future__ import annotations

import json
from pathlib import Path

_PROFILES = json.loads((Path(__file__).parent / "profiles.json").read_text())


def list_job_seekers() -> list[dict]:
    """Return id and display name for each stored job seeker (used by the demo page)."""
    return [{"job_seeker_id": p["job_seeker_id"], "name": p["name"]} for p in _PROFILES]


def get_candidate_profile(job_seeker_id: str) -> dict | None:
    """Return the full stored profile, including personal data, or None if unknown."""
    for profile in _PROFILES:
        if profile["job_seeker_id"] == job_seeker_id:
            return dict(profile)
    return None
