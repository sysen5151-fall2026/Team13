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


def recommend(candidate="JS-001", **kwargs):
    return get_ranked_recommendations(
        {
            "job_seeker_id": candidate,
            "max_results": 10,
            **kwargs
        },
        listing_feed="expanded"
    )


def test_default_preferences_do_not_exclude_jobs():
    result = recommend()
    assert result["batch_summary"]["eligible_jobs"] == 40


def test_broader_role_keeps_all_jobs():
    result = recommend(
        preferred_role="Data Analyst",
        strict_role=False
    )

    assert result["batch_summary"]["eligible_jobs"] == 40
    assert result["batch_summary"]["excluded_by_filters"] == 0


def test_strict_role_filters_jobs():
    result = recommend(
        preferred_role="Data Analyst",
        strict_role=True
    )

    assert 0 < result["batch_summary"]["eligible_jobs"] < 40

    for rec in result["recommendations"]:
        assert "data analyst" in rec["title"].lower()


def test_broader_location_keeps_all_jobs():
    result = recommend(
        preferred_location="Remote",
        strict_location=False
    )

    assert result["batch_summary"]["eligible_jobs"] == 40


def test_strict_location_filters_jobs():
    result = recommend(
        preferred_location="Remote",
        strict_location=True
    )

    assert result["batch_summary"]["eligible_jobs"] == 12

    for rec in result["recommendations"]:
        assert rec["location"] == "Remote"


def test_combined_strict_filters():
    result = recommend(
        preferred_role="Data Analyst",
        preferred_location="Remote",
        strict_role=True,
        strict_location=True
    )

    assert result["batch_summary"]["eligible_jobs"] > 0
    assert result["recommendations"]

    for rec in result["recommendations"]:
        assert "data analyst" in rec["title"].lower()
        assert rec["location"] == "Remote"


def test_case_insensitive_role_filter():
    lower = recommend(
        preferred_role="data analyst",
        strict_role=True
    )

    upper = recommend(
        preferred_role="DATA ANALYST",
        strict_role=True
    )

    assert (
        lower["batch_summary"]["eligible_jobs"]
        == upper["batch_summary"]["eligible_jobs"]
    )


def test_case_insensitive_location_filter():
    result = recommend(
        preferred_location="remote",
        strict_location=True
    )

    assert result["batch_summary"]["eligible_jobs"] == 12


def test_saved_location_used_by_default():
    result = recommend(strict_location=True)

    assert result["batch_summary"]["eligible_jobs"] == 12


def test_explicit_location_overrides_saved_preference():
    result = recommend(
        preferred_location="Ithaca, NY",
        strict_location=True
    )

    assert result["batch_summary"]["eligible_jobs"] == 7

    for rec in result["recommendations"]:
        assert rec["location"] == "Ithaca, NY"


def test_no_matching_role():
    result = recommend(
        preferred_role="Nonexistent Occupation",
        strict_role=True
    )

    assert result["batch_summary"]["eligible_jobs"] == 0
    assert result["recommendations"] == []
    assert result["evaluation_skipped"] is True
    assert result["empty_reason"] == "no_eligible_jobs"


def test_broader_search_retains_related_opportunities():
    result = recommend(
        candidate="JS-020",
        preferred_role="Supply Chain Analyst",
        strict_role=False,
        strict_location=False
    )

    assert result["batch_summary"]["eligible_jobs"] == 40

    assert any(
        "designer" in rec["title"].lower()
        for rec in result["recommendations"]
    )


def test_strict_search_excludes_unrelated_roles():
    result = recommend(
        candidate="JS-020",
        preferred_role="Supply Chain Analyst",
        strict_role=True,
        strict_location=False
    )

    assert result["batch_summary"]["eligible_jobs"] == 1

    for rec in result["recommendations"]:
        assert "supply chain analyst" in rec["title"].lower()


def test_filter_counts_reconcile():
    result = recommend(
        preferred_location="New York, NY",
        strict_location=True
    )

    batch = result["batch_summary"]

    assert batch["eligible_jobs"] == 9

    assert (
        batch["eligible_jobs"]
        + batch["excluded_by_filters"]
        == batch["total_jobs"]
        == 40
    )
