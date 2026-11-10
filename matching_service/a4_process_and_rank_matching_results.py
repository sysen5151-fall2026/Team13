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


def process_and_rank_matching_results(match_scores_and_evidence: list[dict], jobs: list[dict], max_results: int) -> list[dict]:
    """Drop scores below the rule threshold, order by score, and attach the job details."""
    by_id = {job["job_id"]: job for job in jobs}
    kept = [m for m in match_scores_and_evidence
            if m["job_id"] in by_id and m["score"] >= MATCHING_AND_RANKING_RULES["minimum_score"]]
    kept.sort(key=lambda m: m["score"], reverse=True)
    return [{"rank": i + 1, **by_id[m["job_id"]], "score": int(m["score"]), "evidence": m["evidence"]}
            for i, m in enumerate(kept[:max_results])]
