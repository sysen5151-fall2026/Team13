"""A5 Present Recommendations and Explanations.

Function ID: A5
Mechanism:   1.1.5 Recommendation Presentation Subsystem
Inputs:      [6.1] Ranked Matches and Supporting Evidence (A4)
Outputs:     [7] Ranked Job Recommendations and Explanations -> Job Seeker
Requirements: system 1.4.5
"""

from __future__ import annotations


def present_recommendations_and_explanations(ranked_matches: list[dict]) -> list[dict]:
    """Shape ranked matches into recommendations a job seeker can read."""
    return [{
        "rank": m["rank"], "job_id": m["job_id"], "title": m["title"], "company": m["company"],
        "location": m["location"], "match_score": m["score"],
        "explanation": m["evidence"],
        "note": "Advisory only. Applying, interviewing and hiring decisions remain with you and the employer.",
    } for m in ranked_matches]
