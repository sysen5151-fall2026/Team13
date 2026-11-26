
"""Persistent profile management for synthetic demo candidates.

Supports A1 and UC.3 without modifying the original sample dataset.
This module is intended for local demonstration, not production
identity management or authorization.
"""

from __future__ import annotations

import json
import os
from copy import deepcopy
from pathlib import Path
from threading import RLock
from uuid import uuid4

_BASE_FILE = Path(__file__).parent / "profiles.json"
_EXTENDED_FILE = Path(__file__).parent / "profiles_extended.json"
_DEFAULT_UPDATE_FILE = Path(__file__).parent / "profile_updates.json"
_LOCK = RLock()



def _update_path():
    mode = os.environ.get(
        "MATCHING_DATASET", "standard"
    ).strip().lower()

    default_path = _DEFAULT_UPDATE_FILE

    if mode == "expanded":
        default_path = _DEFAULT_UPDATE_FILE.with_name(
            "profile_updates_expanded.json"
        )

    return Path(os.environ.get(
        "MATCHING_PROFILE_STORE",
        str(default_path),
    ))




def _read_base():
    """Load baseline or expanded synthetic candidate datasets."""

    mode = os.environ.get(
        "MATCHING_DATASET", "standard"
    ).strip().lower()

    if mode not in ("standard", "expanded"):
        raise ValueError(
            "MATCHING_DATASET must be standard or expanded"
        )

    profiles = json.loads(
        _BASE_FILE.read_text(encoding="utf-8")
    )

    if mode == "expanded":
        extended = json.loads(
            _EXTENDED_FILE.read_text(encoding="utf-8")
        )
        profiles = profiles + extended

    indexed = {}

    for profile in profiles:
        profile_id = profile["job_seeker_id"]

        if profile_id in indexed:
            raise ValueError(
                f"Duplicate candidate ID: {profile_id}"
            )

        indexed[profile_id] = profile

    return indexed



def _read_updates():
    path = _update_path()

    if not path.exists():
        return {}

    data = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(data, dict):
        raise ValueError("Invalid profile update store")

    return data


def _write_updates(updates):
    path = _update_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    temp = path.with_name(path.name + ".tmp")

    temp.write_text(
        json.dumps(updates, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    temp.replace(path)


def get_all_profiles():
    """Return the original profiles plus saved changes."""
    with _LOCK:
        profiles = _read_base()
        profiles.update(_read_updates())
        return deepcopy(list(profiles.values()))


def get_profile(profile_id):
    for profile in get_all_profiles():
        if profile["job_seeker_id"] == profile_id:
            return profile

    return None


def public_profile(profile):
    """Return only the fields required by the profile editor."""
    return deepcopy({
        "job_seeker_id": profile["job_seeker_id"],
        "name": profile["name"],
        "skills": profile.get("skills", []),
        "experience_years": profile.get("experience_years", 0),
        "preferences": profile.get("preferences") or {},
    })


def _validate_profile(data):
    if not isinstance(data, dict):
        raise ValueError("Profile must be an object")

    name = data.get("name")

    if not isinstance(name, str) or not name.strip():
        raise ValueError("Name is required")

    name = name.strip()

    if len(name) > 100:
        raise ValueError("Name is too long")

    skills = data.get("skills")

    if not isinstance(skills, list):
        raise ValueError("Skills must be a list")

    if len(skills) > 50:
        raise ValueError("A maximum of 50 skills is allowed")

    cleaned = []
    seen = set()

    for skill in skills:
        if not isinstance(skill, str):
            raise ValueError("Each skill must be text")

        skill = skill.strip()

        if not skill or len(skill) > 80:
            raise ValueError("Invalid skill name")

        if skill.lower() not in seen:
            seen.add(skill.lower())
            cleaned.append(skill)

    if not cleaned:
        raise ValueError("At least one skill is required")

    experience = data.get("experience_years")

    if (
        type(experience) not in (int, float)
        or not 0 <= experience <= 50
    ):
        raise ValueError(
            "Experience must be between 0 and 50 years"
        )

    prefs = data.get("preferences", {})

    if not isinstance(prefs, dict):
        raise ValueError("Preferences must be an object")

    validated_prefs = {}

    for field in ("role", "location"):
        value = prefs.get(field, "")

        if not isinstance(value, str) or len(value) > 120:
            raise ValueError(f"Invalid preferred {field}")

        validated_prefs[field] = value.strip()

    return {
        "name": name,
        "skills": cleaned,
        "experience_years": experience,
        "preferences": validated_prefs,
    }


def update_profile(profile_id, data):
    """Save updated professional information."""
    with _LOCK:
        existing = get_profile(profile_id)

        if existing is None:
            raise ValueError("Unknown candidate profile")

        validated = _validate_profile(data)
        updated = {**existing, **validated}

        updates = _read_updates()
        updates[profile_id] = updated
        _write_updates(updates)

        return public_profile(updated)


def create_profile(data):
    """Create a new synthetic demo candidate."""
    validated = _validate_profile(data)

    with _LOCK:
        profile_id = f"JS-DEMO-{uuid4().hex[:8].upper()}"

        profile = {
            "job_seeker_id": profile_id,
            **validated,
        }

        updates = _read_updates()
        updates[profile_id] = profile
        _write_updates(updates)

        return public_profile(profile)


def reset_profile(profile_id):
    """Restore an original profile without changing the base file."""
    with _LOCK:
        base = _read_base()

        if profile_id not in base:
            raise ValueError(
                "Only original sample profiles can be reset"
            )

        updates = _read_updates()
        updates.pop(profile_id, None)
        _write_updates(updates)

        return public_profile(base[profile_id])
