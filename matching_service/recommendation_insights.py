
"""Recommendation transparency and outcome accounting.

Uses the existing A4 ranking threshold and RM.1 results.
Does not modify scoring, eligibility or ranking decisions.
"""

from __future__ import annotations

from .a4_process_and_rank_matching_results import (
    MATCHING_AND_RANKING_RULES,
)


OUTCOME_STATES = (
    "recommended",
    "outside_top_k",
    "below_threshold",
    "excluded_by_filters",
    "unsupported_match",
    "not_evaluated",
    "ranking_withheld",
)


OUTCOME_LABELS = {
    "recommended": "Recommended",
    "outside_top_k": "Outside Top-K",
    "below_threshold": "Below recommendation threshold",
    "excluded_by_filters": "Excluded by filters",
    "unsupported_match": "Insufficient supporting evidence",
    "not_evaluated": "Not evaluated",
    "ranking_withheld": "Ranking withheld",
}


def _normalized(value):
    return str(value or "").strip().casefold()


def _filter_reasons(
    job,
    preferences,
    strict_role,
    strict_location,
):
    """Explain the existing strict-filter decisions."""

    reasons = []

    role = _normalized(preferences.get("role"))
    location = _normalized(preferences.get("location"))

    if (
        strict_role
        and role
        and role not in _normalized(job.get("title"))
    ):
        reasons.append(
            "Job title does not satisfy the strict role preference."
        )

    if (
        strict_location
        and location
        and location != _normalized(job.get("location"))
    ):
        reasons.append(
            "Job location does not satisfy the strict location preference."
        )

    if not reasons:
        reasons.append(
            "Excluded by the current eligibility filters."
        )

    return reasons


def build_recommendation_insights(
    *,
    all_jobs,
    eligible_jobs,
    raw_matches,
    supported_matches,
    recommendations,
    candidate,
    filtering_summary,
    ranking_available=True,
    evaluation_warning=None,
):
    """Assign one mutually exclusive outcome to every job."""

    threshold = MATCHING_AND_RANKING_RULES[
        "minimum_score"
    ]

    eligible_ids = {
        job["job_id"]
        for job in eligible_jobs
    }

    supported_ids = {
        match["job_id"]
        for match in supported_matches
    }

    raw_by_id = {
        match["job_id"]: match
        for match in raw_matches
    }

    recommended_by_id = {
        rec["job_id"]: rec
        for rec in recommendations
    }

    preferences = filtering_summary.get(
        "effective_preferences", {}
    )

    strict_role = filtering_summary.get(
        "strict_role", False
    )

    strict_location = filtering_summary.get(
        "strict_location", False
    )

    candidate_skills = {
        _normalized(skill)
        for skill in candidate.get("skills", [])
        if isinstance(skill, str)
    }

    counts = {
        state: 0
        for state in OUTCOME_STATES
    }

    outcomes = []

    for job in all_jobs:

        job_id = job["job_id"]

        match = raw_by_id.get(job_id)

        score = None
        evidence = None
        rank = None

        if match is not None:
            score = match.get("score")
            evidence = match.get("evidence")

        requirements = job.get("requirements") or []

        matched_skills = [
            skill for skill in requirements
            if _normalized(skill) in candidate_skills
        ]

        missing_skills = [
            skill for skill in requirements
            if _normalized(skill) not in candidate_skills
        ]

        # Use actual pipeline decisions, not estimated scores.
        if job_id not in eligible_ids:

            state = "excluded_by_filters"

            reasons = _filter_reasons(
                job,
                preferences,
                strict_role,
                strict_location,
            )

        elif match is None:

            state = "not_evaluated"

            reasons = [
                "No valid evaluated score is available for this job."
            ]

        elif job_id not in supported_ids:

            state = "unsupported_match"

            reasons = [
                "The match did not pass the existing RM.1 validation."
            ]

        elif score < threshold:

            state = "below_threshold"

            reasons = [
                f"Match score {score} is below "
                f"the recommendation threshold of {threshold}."
            ]

        elif not ranking_available:

            state = "ranking_withheld"

            if evaluation_warning == "mixed_scoring_models":

                reasons = [
                    "Global ranking is unavailable because "
                    "different scoring models were used."
                ]

            else:

                reasons = [
                    "Global ranking is unavailable because "
                    "the evaluation is incomplete."
                ]

        elif job_id in recommended_by_id:

            state = "recommended"

            rank = recommended_by_id[job_id]["rank"]

            reasons = [
                "This job passed matching validation "
                "and entered the final recommendation list."
            ]

        else:

            state = "outside_top_k"

            reasons = [
                "This job passed matching validation, "
                "but was outside the requested Top-K results."
            ]

        counts[state] += 1

        # Do not expose rejected model evidence as trusted advice.
        if state in (
            "unsupported_match",
            "excluded_by_filters",
            "not_evaluated",
            "ranking_withheld",
        ):
            evidence = None

        if state in (
            "excluded_by_filters",
            "not_evaluated",
            "unsupported_match",
            "ranking_withheld",
        ):
            score = None

        skill_coverage = (
            round(
                100 * len(matched_skills)
                / len(requirements),
                2,
            )
            if requirements
            else None
        )

        outcomes.append({
            "job_id": job_id,
            "title": job["title"],
            "company": job.get("company"),
            "location": job.get("location"),
            "state": state,
            "label": OUTCOME_LABELS[state],
            "match_score": score,
            "rank": rank,
            "reasons": reasons,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "skill_coverage_pct": skill_coverage,
            "experience_years": candidate.get(
                "experience_years", 0
            ),
            "minimum_experience_years": job.get(
                "min_experience_years", 0
            ),
            "evidence": evidence,
        })

    total_jobs = len(all_jobs)

    assert sum(counts.values()) == total_jobs

    return {
        "minimum_score": threshold,
        "ranking_available": ranking_available,
        "evaluation_warning": evaluation_warning,
        "total_jobs": total_jobs,
        "outcome_counts": counts,
        "job_outcomes": outcomes,
    }
