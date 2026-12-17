"""A5 presentation helper for UC.2 and UC.5; never changes ranking or scoring.

Use the exact candidate/job snapshot submitted to X.4. The offline reference
formula mirrors the current ADR-0003 scorer; it is not an Ollama explanation.
"""
from __future__ import annotations


def build_match_details(candidate: dict, job: dict, score: int | float,
                        model: str, *, include_preferences: bool = False) -> dict:
    """Return verified input facts and, when appropriate, an offline breakdown."""
    skills = {s.lower() for s in candidate.get('skills') or []}
    required = job.get('requirements') or []
    matched = [r for r in required if r.lower() in skills]
    missing = [r for r in required if r.lower() not in skills]
    years = candidate.get('experience_years') or 0
    minimum = job.get('min_experience_years') or 0
    exp_ok = years >= minimum
    details = {
        'matched_skills': matched, 'missing_skills': missing,
        'required_skill_count': len(required),
        'skill_coverage_pct': round(100 * len(matched) / len(required), 1) if required else None,
        'experience_years': years, 'minimum_experience_years': minimum,
        'experience_requirement_met': exp_ok,
        'score_breakdown': None,
    }
    if not include_preferences or model != 'offline-scorer':
        return details
    prefs = candidate.get('preferences') or {}
    role_ok = bool(prefs.get('role') and prefs['role'].lower() in job.get('title', '').lower())
    loc_ok = bool(prefs.get('location') and prefs['location'].lower() == job.get('location', '').lower())
    components = [
        {'key': 'skills', 'label': 'Required skills', 'points': 70 * len(matched) / len(required) if required else 35, 'maximum': 70},
        {'key': 'experience', 'label': 'Work experience', 'points': 15 if exp_ok else 0, 'maximum': 15},
        {'key': 'role', 'label': 'Role preference', 'points': 10 if role_ok else 0, 'maximum': 10},
        {'key': 'location', 'label': 'Location preference', 'points': 5 if loc_ok else 0, 'maximum': 5},
    ]
    total = sum(c['points'] for c in components)
    # Do not present a numerical attribution if the scorer's result disagrees.
    if round(min(total, 100)) == score:
        details['score_breakdown'] = {'method': 'offline-reference-v1', 'components': components,
                                      'unrounded_total': total, 'rounded_total': score}
    return details
