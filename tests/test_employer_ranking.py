import pytest

from job_seeker_interface.server import dispatch
from resume_profile.profile_store import create_profile


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    monkeypatch.setenv("MATCHING_LLM", "offline")
    monkeypatch.setenv(
        "MATCHING_PROFILE_STORE",
        str(tmp_path / "profiles.json")
    )


def recommend(**kwargs):
    body = {
        "job_id": "J001",
        "max_results": 10,
    }

    body.update(kwargs)

    if "custom_job" in kwargs:
        body.pop("job_id", None)

    code, result = dispatch(
        "POST",
        "/api/v1/candidate-recommendations",
        body,
    )

    assert code == 200, result

    return result


def test_known_top_three_candidates():
    recs = recommend(max_results=3)["recommendations"]

    assert [r["candidate_id"] for r in recs] == [
        "JS-001",
        "JS-004",
        "JS-005",
    ]

    assert [r["match_score"] for r in recs] == [
        100, 100, 95
    ]


def test_candidate_scores_descending():
    recs = recommend()["recommendations"]

    scores = [r["match_score"] for r in recs]

    assert len(scores) == 10
    assert scores == sorted(scores, reverse=True)

    assert all(
        40 <= score <= 100
        for score in scores
    )


def test_candidate_rank_sequence():
    recs = recommend()["recommendations"]

    assert [r["rank"] for r in recs] == list(
        range(1, len(recs) + 1)
    )


def test_unique_candidate_ids():
    recs = recommend()["recommendations"]

    ids = [r["candidate_id"] for r in recs]

    assert len(ids) == len(set(ids))


def test_top_k_consistency():
    top3 = recommend(max_results=3)["recommendations"]
    top5 = recommend(max_results=5)["recommendations"]

    assert len(top3) == 3
    assert len(top5) == 5
    assert top3 == top5[:3]


def test_skill_evidence_matches_job_requirements():
    result = recommend()

    required = {
        s.strip().casefold()
        for s in result["job"]["requirements"]
    }

    for rec in result["recommendations"]:
        candidate_skills = {
            s.strip().casefold()
            for s in rec["skills"]
        }

        details = rec["match_details"]

        matched = {
            s.strip().casefold()
            for s in details["matched_skills"]
        }

        missing = {
            s.strip().casefold()
            for s in details["missing_skills"]
        }

        assert matched == required & candidate_skills
        assert missing == required - candidate_skills


def test_skill_coverage_calculation():
    result = recommend()

    for rec in result["recommendations"]:
        details = rec["match_details"]

        total = len(result["job"]["requirements"])

        assert details["required_skill_count"] == total

        expected = (
            len(details["matched_skills"]) / total * 100
        )

        assert details["skill_coverage_pct"] == pytest.approx(
            expected, abs=0.1
        )


def test_experience_requirement_calculation():
    result = recommend()

    minimum = result["job"]["min_experience_years"]

    for rec in result["recommendations"]:
        details = rec["match_details"]

        assert details["experience_years"] == rec[
            "experience_years"
        ]

        assert details["minimum_experience_years"] == minimum

        assert details["experience_requirement_met"] == (
            rec["experience_years"] >= minimum
        )


def test_required_skill_guardrail():
    result = recommend()

    for rec in result["recommendations"]:
        assert rec["match_details"]["matched_skills"]


def test_candidate_contact_privacy():
    for rec in recommend()["recommendations"]:
        assert "email" not in rec
        assert "phone" not in rec


def test_evidence_available():
    for rec in recommend()["recommendations"]:
        assert isinstance(rec["explanation"], str)
        assert rec["explanation"].strip()


def test_employer_advisory_notice():
    result = recommend()

    assert "advisory" in result["note"].lower()
    assert "employer" in result["note"].lower()


def test_offline_model_consistency():
    result = recommend()

    assert result["model"] == "offline-scorer"

    assert all(
        r["model"] == "offline-scorer"
        for r in result["recommendations"]
    )


def test_no_misleading_score_breakdown():
    for rec in recommend()["recommendations"]:
        assert rec["match_details"]["score_breakdown"] is None


def test_custom_hiring_criteria_preserved():
    result = recommend(
        custom_job={
            "title": "Supply Chain Analyst",
            "requirements": [
                "Excel", "SQL", "Demand Forecasting"
            ],
            "min_experience_years": 2,
        },
        max_results=5,
    )

    job = result["job"]

    assert job["title"] == "Supply Chain Analyst"
    assert job["company"] == "Demo Company"
    assert job["location"] == "Unspecified"
    assert job["min_experience_years"] == 2

    assert job["requirements"] == [
        "Excel", "SQL", "Demand Forecasting"
    ]

    assert job["job_id"].startswith("J-CUSTOM-")


def test_custom_hiring_changes_recommendations():
    data_recs = recommend(
        max_results=5
    )["recommendations"]

    supply_recs = recommend(
        custom_job={
            "title": "Supply Chain Analyst",
            "requirements": [
                "Excel", "SQL", "Demand Forecasting"
            ],
            "min_experience_years": 2,
        },
        max_results=5,
    )["recommendations"]

    assert data_recs
    assert supply_recs

    assert [
        r["candidate_id"] for r in data_recs
    ] != [
        r["candidate_id"] for r in supply_recs
    ]


def test_custom_skill_deduplication():
    result = recommend(
        custom_job={
            "title": "Data Analyst",
            "requirements": [
                "Python", "python", " SQL "
            ],
        }
    )

    assert result["job"]["requirements"] == [
        "Python", "SQL"
    ]


def test_no_supported_candidates_returns_empty_list():
    result = recommend(
        custom_job={
            "title": "Specialist",
            "requirements": [
                "Unique Nonexistent Demo Skill"
            ],
        }
    )

    assert result["recommendations"] == []


def test_new_profile_participates_in_employer_matching():
    created = create_profile({
        "name": "Synthetic Specialist",
        "skills": [
            "Unique Demo Engineering Skill"
        ],
        "experience_years": 5,
        "preferences": {
            "role": "Demo Engineer",
            "location": "Remote",
        },
    })

    result = recommend(
        custom_job={
            "title": "Demo Engineer",
            "location": "Remote",
            "requirements": [
                "Unique Demo Engineering Skill"
            ],
            "min_experience_years": 3,
        },
        max_results=5,
    )

    recs = result["recommendations"]

    assert len(recs) == 1

    assert recs[0]["candidate_id"] == created[
        "job_seeker_id"
    ]

    assert recs[0]["rank"] == 1
    assert recs[0]["match_score"] == 100
