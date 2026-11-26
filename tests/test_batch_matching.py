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


def recommend(**kwargs):
    request = {
        "job_seeker_id": "JS-001",
        "max_results": 5,
        **kwargs
    }
    return get_ranked_recommendations(
        request,
        listing_feed="expanded"
    )


def test_all_40_jobs_submitted():
    result = recommend()
    batch = result["batch_summary"]

    assert batch["total_jobs"] == 40
    assert batch["eligible_jobs"] == 40
    assert batch["submitted_jobs"] == 40
    assert batch["not_submitted_jobs"] == 0


def test_five_batches_of_eight():
    result = recommend()
    batch = result["batch_summary"]

    assert batch["batch_count"] == 5
    assert batch["batch_size"] == 8
    assert batch["attempted_batches"] == 5
    assert batch["completed_batches"] == 5
    assert batch["failed_batches"] == 0

    assert all(
        b["job_count"] == 8
        for b in batch["batch_results"]
    )


def test_full_evaluation_coverage():
    batch = recommend()["batch_summary"]

    assert batch["evaluated_jobs"] == 40
    assert batch["unevaluated_jobs"] == 0
    assert batch["coverage_pct"] == 100
    assert batch["evaluation_complete"] is True


def test_no_duplicate_or_missing_jobs():
    batch = recommend()["batch_summary"]

    ids = [
        job_id
        for b in batch["batch_results"]
        for job_id in b["job_ids"]
    ]

    assert len(ids) == 40
    assert len(set(ids)) == 40
    assert set(ids) == {
        f"J{i:03d}" for i in range(1, 41)
    }


def test_global_score_order():
    result = recommend()
    scores = [
        r["match_score"]
        for r in result["recommendations"]
    ]

    assert len(scores) == 5
    assert scores == sorted(scores, reverse=True)
    assert all(40 <= score <= 100 for score in scores)


def test_global_rank_sequence():
    recommendations = recommend()["recommendations"]

    assert [r["rank"] for r in recommendations] == [
        1, 2, 3, 4, 5
    ]


def test_top_k_consistency():
    top3 = recommend(max_results=3)["recommendations"]
    top5 = recommend(max_results=5)["recommendations"]

    assert len(top3) == 3
    assert len(top5) == 5
    assert top3 == top5[:3]


def test_remote_filter_batch_partition():
    result = recommend(
        preferred_location="Remote",
        strict_location=True
    )
    batch = result["batch_summary"]

    assert batch["eligible_jobs"] == 12
    assert batch["excluded_by_filters"] == 28
    assert batch["batch_count"] == 2

    assert [
        b["job_count"]
        for b in batch["batch_results"]
    ] == [8, 4]

    assert batch["evaluated_jobs"] == 12
    assert batch["coverage_pct"] == 100


def test_zero_eligible_jobs_skips_evaluation():
    result = recommend(
        preferred_location="Nonexistent Location",
        strict_location=True
    )
    batch = result["batch_summary"]

    assert batch["eligible_jobs"] == 0
    assert batch["excluded_by_filters"] == 40
    assert batch["batch_count"] == 0
    assert batch["evaluated_jobs"] == 0
    assert result["recommendations"] == []
    assert result["evaluation_skipped"] is True
    assert result["empty_reason"] == "no_eligible_jobs"


def test_standard_feed_backward_compatibility(monkeypatch):
    monkeypatch.setenv("MATCHING_DATASET", "standard")

    result = get_ranked_recommendations(
        {
            "job_seeker_id": "JS-001",
            "max_results": 3
        },
        listing_feed="standard"
    )

    assert len(result["recommendations"]) == 3
    assert "batch_summary" not in result


def test_single_scoring_engine():
    result = recommend()

    assert result["model"] == "offline-scorer"
    assert result["batch_summary"]["models_used"] == [
        "offline-scorer"
    ]
