import pytest
from collections import Counter
from matching_service import get_ranked_recommendations


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    monkeypatch.setenv("MATCHING_LLM", "offline")
    monkeypatch.setenv(
        "MATCHING_PROFILE_STORE",
        str(tmp_path / "profiles.json")
    )


def recommend(**kwargs):
    return get_ranked_recommendations(
        {
            "job_seeker_id": "JS-001",
            "max_results": 5,
            **kwargs
        },
        listing_feed="expanded"
    )


def insights(**kwargs):
    return recommend(**kwargs)["recommendation_insights"]


def test_insights_available():
    result = insights()

    assert result["total_jobs"] == 40
    assert result["ranking_available"] is True
    assert result["minimum_score"] == 40


def test_every_job_has_an_outcome():
    result = insights()

    assert len(result["job_outcomes"]) == 40


def test_unique_job_outcomes():
    outcomes = insights()["job_outcomes"]
    ids = [j["job_id"] for j in outcomes]

    assert len(ids) == len(set(ids)) == 40

    assert set(ids) == {
        f"J{i:03d}" for i in range(1, 41)
    }


def test_outcome_counts_reconcile():
    result = insights()

    assert sum(result["outcome_counts"].values()) == 40


def test_normal_search_outcome_distribution():
    counts = insights()["outcome_counts"]

    assert counts["recommended"] == 5
    assert counts["outside_top_k"] == 12
    assert counts["below_threshold"] == 23
    assert counts["excluded_by_filters"] == 0
    assert counts["unsupported_match"] == 0
    assert counts["not_evaluated"] == 0
    assert counts["ranking_withheld"] == 0


def test_top_three_outcome_distribution():
    counts = insights(max_results=3)["outcome_counts"]

    assert counts["recommended"] == 3
    assert counts["outside_top_k"] == 14
    assert counts["below_threshold"] == 23


def test_remote_search_outcome_distribution():
    counts = insights(
        preferred_location="Remote",
        strict_location=True
    )["outcome_counts"]

    assert counts["recommended"] == 5
    assert counts["outside_top_k"] == 2
    assert counts["below_threshold"] == 5
    assert counts["excluded_by_filters"] == 28

    assert sum(counts.values()) == 40


def test_zero_eligible_jobs_all_excluded():
    result = insights(
        preferred_location="Nonexistent Location",
        strict_location=True
    )

    counts = result["outcome_counts"]

    assert counts["excluded_by_filters"] == 40
    assert counts["recommended"] == 0
    assert counts["outside_top_k"] == 0
    assert counts["below_threshold"] == 0


def test_outcome_counts_match_individual_records():
    result = insights()

    observed = Counter(
        item["state"]
        for item in result["job_outcomes"]
    )

    for status, count in result["outcome_counts"].items():
        assert observed[status] == count


def test_recommended_ids_match_ranked_results():
    result = recommend()

    ranked_ids = {
        r["job_id"]
        for r in result["recommendations"]
    }

    outcome_ids = {
        j["job_id"]
        for j in result["recommendation_insights"]["job_outcomes"]
        if j["state"] == "recommended"
    }

    assert outcome_ids == ranked_ids


def test_below_threshold_scores():
    result = insights()

    for job in result["job_outcomes"]:
        if job["state"] == "below_threshold":
            assert 0 <= job["match_score"] < 40


def test_outside_top_k_meets_threshold():
    result = insights()

    for job in result["job_outcomes"]:
        if job["state"] == "outside_top_k":
            assert 40 <= job["match_score"] <= 100
            assert job["rank"] is None


def test_excluded_jobs_have_no_score():
    result = insights(
        preferred_location="Remote",
        strict_location=True
    )

    for job in result["job_outcomes"]:
        if job["state"] == "excluded_by_filters":
            assert job["match_score"] is None
            assert job["rank"] is None


def test_recommended_outcome_ranks():
    result = insights()

    ranks = sorted(
        job["rank"]
        for job in result["job_outcomes"]
        if job["state"] == "recommended"
    )

    assert ranks == [1, 2, 3, 4, 5]


def test_supported_outcome_categories():
    result = insights()

    expected = {
        "recommended",
        "outside_top_k",
        "below_threshold",
        "excluded_by_filters",
        "unsupported_match",
        "not_evaluated",
        "ranking_withheld",
    }

    assert set(result["outcome_counts"]) == expected

    for job in result["job_outcomes"]:
        assert job["state"] in expected
