"""Employer/recruiter candidate recommendations for the synthetic demo dataset.

Uses the existing A3.3 request constructor, X.4 scoring interface and A4 RM.1
validation. No changes to the shared scoring service are required. This demo
assumes permission to evaluate its sample profiles; it is not an authorization
implementation for real applicant data.
"""
from __future__ import annotations

from uuid import uuid4

import job_posting_source
import llm_model_service
import resume_profile
from job_seeker_interface.match_explanations import build_match_details

from matching_service import a6_monitor_and_support_platform_operations as a6
from matching_service.a4_process_and_rank_matching_results import (
    filter_supported_matches,
    process_and_rank_matching_results,
)
from matching_service.prepare_matching_requests import construct_structured_matching_requests
from matching_service.prepare_matching_requests.a3_2_assemble_matching_information import (
    MATCHING_PROFILE_FIELDS, JOB_FIELDS,
)


def _validate_custom_job(custom_job: dict) -> dict:
    """Validate temporary hiring criteria for the synthetic demo."""

    if not isinstance(custom_job, dict):
        raise ValueError("custom_job must be an object")

    job = {
        "job_id": f"J-CUSTOM-{uuid4().hex[:8].upper()}"
    }

    # Validate basic job information.
    for field in ("title", "company", "location"):
        defaults = {
            "company": "Demo Company",
            "location": "Unspecified",
        }

        value = custom_job.get(field, "")

        if not isinstance(value, str):
            raise ValueError(f"{field} must be a string")

        value = value.strip()

        if not value:
            if field == "title":
                raise ValueError("title is required")

            value = defaults[field]

        if len(value) > 120:
            raise ValueError(
                f"{field} must not exceed 120 characters"
            )

        job[field] = value

    # Validate and deduplicate required skills.
    requirements = custom_job.get("requirements")

    if not isinstance(requirements, list):
        raise ValueError("requirements must be a list")

    if not 1 <= len(requirements) <= 50:
        raise ValueError(
            "Provide between 1 and 50 required skills"
        )

    skills = []
    seen = set()

    for skill in requirements:
        if not isinstance(skill, str) or not skill.strip():
            raise ValueError(
                "Every required skill must be a nonempty string"
            )

        skill = skill.strip()

        if len(skill) > 80:
            raise ValueError(
                "Each skill must not exceed 80 characters"
            )

        key = skill.lower()

        if key not in seen:
            seen.add(key)
            skills.append(skill)

    job["requirements"] = skills

    # Validate the minimum experience requirement.
    experience = custom_job.get("min_experience_years", 0)

    if type(experience) is not int or not 0 <= experience <= 50:
        raise ValueError(
            "min_experience_years must be an integer from 0 to 50"
        )

    job["min_experience_years"] = experience

    return job




def get_ranked_candidates(
    job_id: str | None = None,
    max_results: int = 3,
    custom_job: dict | None = None,
) -> dict:
    """Rank demo candidates using an existing job or custom hiring criteria."""

    if type(max_results) is not int or not 1 <= max_results <= 10:
        raise ValueError(
            "max_results must be an integer from 1 to 10"
        )

    # Exactly one job source must be provided.
    if (job_id is None) == (custom_job is None):
        raise ValueError(
            "Provide either job_id or custom_job, not both"
        )

    if custom_job is not None:
        # UC.6: Employer defines temporary hiring criteria.
        job = _validate_custom_job(custom_job)

    else:
        # Existing standard-feed job selection.
        job = next(
            (
                j for j in job_posting_source.get_job_listings()
                if j["job_id"] == job_id
            ),
            None,
        )

        if job is None:
            raise ValueError("Unknown job_id")

    job = {field: job.get(field) for field in JOB_FIELDS}

    request_id = f"EMP-{uuid4().hex[:12].upper()}"
    rows, models = [], set()
    rejected = 0
    for i, seeker in enumerate(resume_profile.list_job_seekers(), 1):
        profile = resume_profile.get_candidate_profile(seeker['job_seeker_id'])
        if profile is None:
            continue
        candidate = {field: profile.get(field) for field in MATCHING_PROFILE_FIELDS}
        a6.record_data_access(seeker['job_seeker_id'], 'demo recruiter matching',
                              sorted(candidate))
        structured = construct_structured_matching_requests({
            'request_id': f'{request_id}-{i}', 'candidate': candidate,
            'jobs': [job], 'max_results': 1,
            'preferences': candidate.get('preferences') or {},
        })
        response = llm_model_service.evaluate_matches(structured)
        models.add(response['model'])
        checked = filter_supported_matches(response['matches'], [job], candidate)
        rejected += checked['rejected_count']
        ranked = process_and_rank_matching_results(checked['matches'], [job], 1)
        if not ranked:
            continue
        
        match = ranked[0]
        rows.append({
            'candidate_id': seeker['job_seeker_id'], 'name': seeker['name'],
            'skills': candidate.get('skills') or [],
            'experience_years': candidate.get('experience_years'),
            'match_score': match['score'], 'explanation': match['evidence'],
            'model': response['model'],
            'match_details': build_match_details(
                candidate,
                job,
                match['score'],
                response['model'],
                include_preferences=False,
            ),
        })

    mixed = len(models) > 1
    if mixed:
        # D6: a single ordered list requires a comparable scoring scale.
        rows.clear()
    rows.sort(key=lambda row: (-row['match_score'], row['candidate_id']))
    recommendations = [dict(row, rank=i) for i, row in enumerate(rows[:max_results], 1)]
    quality = {'risk_id': 'R1', 'rejected_count': rejected,
               'rule': 'skill overlap and score within the skill-coverage ceiling'}
    a6.record_status([{'request_id': request_id, 'stage': 'A4 recruiter match support guardrail',
                       'state': 'completed', **quality}])
    result = {'request_id': request_id, 'job': job, 'recommendations': recommendations,
            'model': next(iter(models)) if len(models) == 1 else ('mixed' if models else None),
            'matching_quality': quality,
            'note': 'Advisory only. Hiring decisions remain with the employer.'}

    if mixed:
        result['evaluation_warning'] = 'mixed_scoring_models'
        result['note'] = 'Ranking paused. Different scoring engines were used. Retry with one scoring engine.'
        a6.record_status([{'request_id': request_id, 'stage': 'A4 recruiter ranking',
                           'state': 'failed', 'failure_category': 'mixed_scoring_models'}])
    return result
