"""A4 Process and Rank Matching Results.

Function ID: A4
Mechanism:   1.1.4 Ranking Engine Subsystem
Inputs:      [6] Match Scores and Supporting Evidence (LLM / AI Model Service)
Controls:    Matching and Ranking Rules
Outputs:     [6.1] Ranked Matches and Supporting Evidence -> A5
             Matching Processing Status -> A6
Requirements: system 1.4.4
"""

from __future__ import annotations

MATCHING_AND_RANKING_RULES = {"minimum_score": 40}


def filter_supported_matches(matches: list[dict], jobs: list[dict], candidate: dict) -> dict:
    """RM.1 mitigate R1 before A4 ranking using the requesting candidate's skills.

    Require an exact, case-insensitive overlap with a stated job requirement.
    Missing support yields fewer recommendations, including an empty result.
    """
    # Use the same request data that was sent to X.4, without model-generated facts.
    jobs_by_id = {}
    for job in jobs:
        jobs_by_id[job["job_id"]] = job
    candidate_skills = set()
    for skill in candidate.get("skills") or []:
        if isinstance(skill, str) and skill.strip():
            candidate_skills.add(skill.strip().casefold())

    # Reject ambiguous duplicate IDs as well as malformed score/evidence rows.
    id_counts = {}
    for match in matches:
        if isinstance(match, dict) and isinstance(match.get("job_id"), str):
            job_id = match["job_id"]
            id_counts[job_id] = id_counts.get(job_id, 0) + 1

    accepted = []
    for match in matches:
        if not isinstance(match, dict):
            continue
        job_id = match.get("job_id")
        if not isinstance(job_id, str) or job_id not in jobs_by_id or id_counts[job_id] != 1:
            continue
        score = match.get("score")
        if type(score) not in (int, float) or not 0 <= score <= 100:
            continue
        evidence = match.get("evidence")
        if not isinstance(evidence, str) or not evidence.strip():
            continue

        # A4 already drops low scores. Check skill support for rows that could be shown.
        if score < MATCHING_AND_RANKING_RULES["minimum_score"]:
            accepted.append(match)
            continue

        # A high score alone cannot establish that a job matches the profile.
        required = [skill.strip().casefold() for skill in jobs_by_id[job_id].get("requirements") or []
                    if isinstance(skill, str) and skill.strip()]
        hits = sum(skill in candidate_skills for skill in required)
        if not hits:
            continue

        # D4: use the reference scorer's most generous non-skill allowance.
        # Exclude unsupported scores without changing or replacing a model score.
        ceiling = round(70 * hits / len(required) + 30)
        if score <= ceiling:
            accepted.append(match)

    return {"matches": accepted, "rejected_count": len(matches) - len(accepted)}


def process_and_rank_matching_results(match_scores_and_evidence: list[dict], jobs: list[dict], max_results: int) -> list[dict]:
    """Drop scores below the rule threshold, order by score, and attach the job details."""
    by_id = {job["job_id"]: job for job in jobs}
    kept = [m for m in match_scores_and_evidence
            if m["job_id"] in by_id and m["score"] >= MATCHING_AND_RANKING_RULES["minimum_score"]]
    kept.sort(key=lambda m: m["score"], reverse=True)
    return [{"rank": i + 1, **by_id[m["job_id"]], "score": int(m["score"]), "evidence": m["evidence"]}
            for i, m in enumerate(kept[:max_results])]
