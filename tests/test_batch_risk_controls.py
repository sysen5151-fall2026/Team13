import pytest
from collections import Counter

import llm_model_service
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
            **kwargs,
        },
        listing_feed="expanded",
    )


def inject_fault(monkeypatch, transform, target_batch=3):
    original = llm_model_service.evaluate_matches
    calls = {"count": 0}

    def modified(structured):
        calls["count"] += 1

        response = original(structured)

        if calls["count"] == target_batch:
            return transform(response)

        return response

    monkeypatch.setattr(
        llm_model_service,
        "evaluate_matches",
        modified,
    )

    return calls


def assert_incomplete(result):
    batch = result["batch_summary"]

    assert batch["attempted_batches"] == 5
    assert batch["completed_batches"] == 4
    assert batch["failed_batches"] == 1
    assert batch["evaluated_jobs"] == 32
    assert batch["unevaluated_jobs"] == 8
    assert batch["coverage_pct"] == 80
    assert batch["evaluation_complete"] is False

    assert result["evaluation_warning"] == (
        "incomplete_evaluation"
    )

    assert result["recommendations"] == []

    assert result["flows"][
        "6.1 Ranked Matches and Supporting Evidence"
    ] == []

    assert result["recommendation_insights"][
        "ranking_available"
    ] is False


def test_model_exception_withholds_ranking(monkeypatch):
    def fail(response):
        raise RuntimeError("Simulated model failure")

    calls = inject_fault(monkeypatch, fail)
    result = recommend()

    assert calls["count"] == 5
    assert_incomplete(result)


def test_missing_job_score_rejected(monkeypatch):
    def mutate(response):
        response["matches"].pop()
        return response

    inject_fault(monkeypatch, mutate)

    assert_incomplete(recommend())


def test_duplicate_job_score_rejected(monkeypatch):
    def mutate(response):
        response["matches"].append(
            dict(response["matches"][0])
        )
        return response

    inject_fault(monkeypatch, mutate)

    assert_incomplete(recommend())


def test_unknown_job_id_rejected(monkeypatch):
    def mutate(response):
        response["matches"][0]["job_id"] = "J-UNKNOWN"
        return response

    inject_fault(monkeypatch, mutate)

    assert_incomplete(recommend())


@pytest.mark.parametrize(
    "invalid_score",
    [-1, 101, True, 50.5, "80", None],
)
def test_invalid_scores_rejected(monkeypatch, invalid_score):
    def mutate(response):
        response["matches"][0]["score"] = invalid_score
        return response

    inject_fault(monkeypatch, mutate)

    assert_incomplete(recommend())


@pytest.mark.parametrize(
    "invalid_evidence",
    ["", "   ", None, 123],
)
def test_missing_or_invalid_evidence(monkeypatch, invalid_evidence):
    def mutate(response):
        response["matches"][0]["evidence"] = invalid_evidence
        return response

    inject_fault(monkeypatch, mutate)

    assert_incomplete(recommend())


def test_invalid_model_identifier(monkeypatch):
    def mutate(response):
        response["model"] = ""
        return response

    inject_fault(monkeypatch, mutate)

    assert_incomplete(recommend())


def test_invalid_matches_structure(monkeypatch):
    def mutate(response):
        response["matches"] = {}
        return response

    inject_fault(monkeypatch, mutate)

    assert_incomplete(recommend())


def test_invalid_match_entry(monkeypatch):
    def mutate(response):
        response["matches"][0] = "invalid entry"
        return response

    inject_fault(monkeypatch, mutate)

    assert_incomplete(recommend())


def test_failed_batch_does_not_commit_partial_scores(monkeypatch):
    def mutate(response):
        response["matches"].pop()
        return response

    inject_fault(monkeypatch, mutate)

    result = recommend()
    assert_incomplete(result)

    records = result["batch_summary"]["batch_results"]

    failed = [
        b for b in records
        if b["state"] == "failed"
    ]

    assert len(failed) == 1
    assert failed[0]["batch_number"] == 3
    assert failed[0]["evaluated_jobs"] == 0

    failed_ids = set(failed[0]["job_ids"])

    committed_ids = {
        m["job_id"]
        for m in result["flows"][
            "6 Match Scores and Supporting Evidence"
        ]
    }

    assert len(committed_ids) == 32
    assert failed_ids.isdisjoint(committed_ids)


def test_unevaluated_jobs_have_no_scores(monkeypatch):
    def fail(response):
        raise RuntimeError("Simulated unavailable model")

    inject_fault(monkeypatch, fail)

    result = recommend()
    outcomes = result[
        "recommendation_insights"
    ]["job_outcomes"]

    unevaluated = [
        job for job in outcomes
        if job["state"] == "not_evaluated"
    ]

    assert len(unevaluated) == 8

    for job in unevaluated:
        assert job["match_score"] is None
        assert job["rank"] is None
        assert job["evidence"] is None


def test_incomplete_outcome_counts_reconcile(monkeypatch):
    def fail(response):
        raise RuntimeError("Simulated model failure")

    inject_fault(monkeypatch, fail)

    result = recommend()
    insights = result["recommendation_insights"]

    assert insights["total_jobs"] == 40
    assert len(insights["job_outcomes"]) == 40

    counts = insights["outcome_counts"]

    assert sum(counts.values()) == 40
    assert counts["not_evaluated"] == 8
    assert counts["recommended"] == 0
    assert counts["ranking_withheld"] > 0

    observed = Counter(
        j["state"] for j in insights["job_outcomes"]
    )

    for state, count in counts.items():
        assert observed[state] == count


def test_mixed_models_withhold_global_ranking(monkeypatch):
    def mutate(response):
        response["model"] = "simulated-alternative-model"
        return response

    inject_fault(monkeypatch, mutate)

    result = recommend()
    batch = result["batch_summary"]

    assert batch["completed_batches"] == 5
    assert batch["failed_batches"] == 0
    assert batch["evaluated_jobs"] == 40
    assert batch["coverage_pct"] == 100
    assert batch["evaluation_complete"] is True

    assert result["model"] == "mixed"

    assert set(batch["models_used"]) == {
        "offline-scorer",
        "simulated-alternative-model",
    }

    assert result["evaluation_warning"] == (
        "mixed_scoring_models"
    )

    assert result["recommendations"] == []

    assert result["recommendation_insights"][
        "ranking_available"
    ] is False


def test_mixed_model_outcomes_reconcile(monkeypatch):
    def mutate(response):
        response["model"] = "simulated-alternative-model"
        return response

    inject_fault(monkeypatch, mutate)

    result = recommend()
    insights = result["recommendation_insights"]
    counts = insights["outcome_counts"]

    assert counts["recommended"] == 0
    assert counts["ranking_withheld"] == 17
    assert counts["below_threshold"] == 23
    assert counts["not_evaluated"] == 0
    assert sum(counts.values()) == 40

    for job in insights["job_outcomes"]:
        if job["state"] == "ranking_withheld":
            assert job["match_score"] is None
            assert job["rank"] is None


def test_r1_guardrail_rejects_unsupported_high_score(monkeypatch):
    def mutate(response):
        for match in response["matches"]:
            if match["job_id"] == "J002":
                match["score"] = 100
                match["evidence"] = (
                    "Simulated unsupported recommendation"
                )

        return response

    inject_fault(monkeypatch, mutate, target_batch=1)

    result = recommend()

    assert result["batch_summary"]["coverage_pct"] == 100
    assert result["batch_summary"]["failed_batches"] == 0

    assert result["matching_quality"]["risk_id"] == "R1"

    assert result["matching_quality"]["rejected_count"] == 1

    assert "J002" not in {
        r["job_id"] for r in result["recommendations"]
    }

    outcome = next(
        j for j in result[
            "recommendation_insights"
        ]["job_outcomes"]
        if j["job_id"] == "J002"
    )

    assert outcome["state"] == "unsupported_match"
    assert outcome["match_score"] is None
    assert outcome["rank"] is None
    assert outcome["matched_skills"] == []


def test_all_batches_fail_safely(monkeypatch):
    def fail(structured):
        raise RuntimeError("Simulated total model outage")

    monkeypatch.setattr(
        llm_model_service,
        "evaluate_matches",
        fail,
    )

    result = recommend()
    batch = result["batch_summary"]

    assert batch["attempted_batches"] == 5
    assert batch["failed_batches"] == 5
    assert batch["completed_batches"] == 0
    assert batch["evaluated_jobs"] == 0
    assert batch["unevaluated_jobs"] == 40
    assert batch["coverage_pct"] == 0
    assert batch["evaluation_complete"] is False

    assert result["model"] is None
    assert result["recommendations"] == []
    assert result["evaluation_warning"] == (
        "incomplete_evaluation"
    )

    assert result["recommendation_insights"][
        "outcome_counts"
    ]["not_evaluated"] == 40


def test_zero_eligible_jobs_does_not_call_model(monkeypatch):
    calls = {"count": 0}

    def unexpected_call(structured):
        calls["count"] += 1
        raise AssertionError("Model should not be called")

    monkeypatch.setattr(
        llm_model_service,
        "evaluate_matches",
        unexpected_call,
    )

    result = recommend(
        preferred_location="Nonexistent Location",
        strict_location=True,
    )

    assert calls["count"] == 0
    assert result["evaluation_skipped"] is True
    assert result["recommendations"] == []

    assert result["batch_summary"]["coverage_pct"] is None

    assert result["matching_quality"]["evaluated"] is False
