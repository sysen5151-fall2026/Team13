import pytest
from matching_service import get_ranked_recommendations


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    monkeypatch.setenv("MATCHING_LLM", "offline")
    monkeypatch.setenv(
        "MATCHING_PROFILE_STORE",
        str(tmp_path / "profiles.json")
    )


def recommendations(**kwargs):
    result = get_ranked_recommendations(
        {
            "job_seeker_id": "JS-001",
            "max_results": 10,
            **kwargs
        },
        listing_feed="expanded"
    )

    return result["recommendations"]


def top_job():
    return next(
        r for r in recommendations()
        if r["job_id"] == "J001"
    )


def test_match_details_available():
    recs = recommendations()

    assert recs

    for rec in recs:
        assert isinstance(rec["match_details"], dict)


def test_exact_matched_skills():
    details = top_job()["match_details"]

    assert set(details["matched_skills"]) == {
        "Python", "SQL"
    }


def test_no_missing_skills_for_perfect_match():
    details = top_job()["match_details"]

    assert details["missing_skills"] == []
    assert details["required_skill_count"] == 2


def test_perfect_skill_coverage():
    assert (
        top_job()["match_details"]["skill_coverage_pct"]
        == 100
    )


def test_skill_counts_reconcile():
    for rec in recommendations():
        d = rec["match_details"]

        assert (
            len(d["matched_skills"])
            + len(d["missing_skills"])
            == d["required_skill_count"]
        )


def test_skill_coverage_formula():
    for rec in recommendations():
        d = rec["match_details"]

        if d["required_skill_count"]:
            expected = (
                len(d["matched_skills"])
                / d["required_skill_count"]
                * 100
            )

            assert d["skill_coverage_pct"] == pytest.approx(
                expected, abs=0.1
            )


def test_matched_and_missing_skills_disjoint():
    for rec in recommendations():
        d = rec["match_details"]

        matched = {
            s.casefold() for s in d["matched_skills"]
        }

        missing = {
            s.casefold() for s in d["missing_skills"]
        }

        assert matched.isdisjoint(missing)


def test_experience_values():
    d = top_job()["match_details"]

    assert d["experience_years"] == 3
    assert d["minimum_experience_years"] == 2
    assert d["experience_requirement_met"] is True


def test_experience_requirement_logic():
    for rec in recommendations():
        d = rec["match_details"]

        expected = (
            d["experience_years"]
            >= d["minimum_experience_years"]
        )

        assert d["experience_requirement_met"] == expected


def test_offline_score_breakdown_available():
    for rec in recommendations():
        breakdown = rec["match_details"]["score_breakdown"]

        assert breakdown is not None
        assert breakdown["method"] == "offline-reference-v1"


def test_score_component_weights():
    breakdown = top_job()["match_details"]["score_breakdown"]

    maxima = {
        c["key"]: c["maximum"]
        for c in breakdown["components"]
    }

    assert maxima == {
        "skills": 70,
        "experience": 15,
        "role": 10,
        "location": 5,
    }

    assert sum(maxima.values()) == 100


def test_score_components_within_bounds():
    for rec in recommendations():
        breakdown = rec["match_details"]["score_breakdown"]

        for component in breakdown["components"]:
            assert (
                0 <= component["points"]
                <= component["maximum"]
            )


def test_score_breakdown_reconciles():
    for rec in recommendations():
        breakdown = rec["match_details"]["score_breakdown"]

        total = sum(
            c["points"]
            for c in breakdown["components"]
        )

        assert total == pytest.approx(
            breakdown["unrounded_total"],
            abs=0.1
        )

        assert (
            breakdown["rounded_total"]
            == rec["match_score"]
        )


def test_perfect_match_score():
    rec = top_job()

    assert rec["match_score"] == 100

    points = {
        c["key"]: c["points"]
        for c in rec["match_details"]["score_breakdown"]["components"]
    }

    assert points == {
        "skills": 70,
        "experience": 15,
        "role": 10,
        "location": 5,
    }


def test_explanation_and_advisory_present():
    for rec in recommendations():
        assert isinstance(rec["explanation"], str)
        assert rec["explanation"].strip()
        assert "advisory" in rec["note"].lower()
