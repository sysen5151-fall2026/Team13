"""Chapter 12 RM.1 failure-path tests, traced to R1 and A4."""

import pytest

import llm_model_service
from job_seeker_interface.server import dispatch
from matching_service import a6_monitor_and_support_platform_operations as a6
from matching_service.a4_process_and_rank_matching_results import filter_supported_matches


def test_R1_blocks_well_formed_but_wrong_match_through_product(monkeypatch):
    """A fabricated perfect UX match for the data analyst passes the old schema check."""
    wrong = [{"job_id": "J005", "score": 100, "evidence": "Candidate is an expert in Figma and prototyping."}]
    assert llm_model_service._valid(wrong, {"J005"})
    monkeypatch.setattr(llm_model_service, "evaluate_matches", lambda request: {"model": "adversarial-test", "matches": wrong})
    code, result = dispatch("POST", "/api/v1/recommendations", {"job_seeker_id": "JS-001", "request_id": "REQ-R1-WRONG"})
    assert code == 200
    assert result["recommendations"] == []
    assert result["matching_quality"]["rejected_count"] == 1
    status = a6.status_history(result["request_id"])[-1]
    assert status["risk_id"] == "R1" and status["rejected_count"] == 1
    assert "evidence" not in status and "skills" not in status


def test_R1_preserves_supported_matches_when_wrong_match_is_injected(monkeypatch):
    """One unsupported score cannot displace a supported job in the final ranking."""
    matches = [
        {"job_id": "J005", "score": 100, "evidence": "Invented Figma experience."},
        {"job_id": "J001", "score": 90, "evidence": "Matches Python and SQL."},
    ]
    monkeypatch.setattr(llm_model_service, "evaluate_matches", lambda request: {"model": "adversarial-test", "matches": matches})
    code, result = dispatch("POST", "/api/v1/recommendations", {"job_seeker_id": "JS-001"})
    assert code == 200
    assert [job["job_id"] for job in result["recommendations"]] == ["J001"]


@pytest.mark.parametrize("score", [float("nan"), float("inf"), -1, 101, True])
def test_R1_rejects_invalid_numeric_scores(score):
    """Non-finite values and booleans cannot pass as recommendation scores."""
    result = filter_supported_matches(
        [{"job_id": "J1", "score": score, "evidence": "Python"}],
        [{"job_id": "J1", "requirements": ["Python"]}],
        {"skills": ["Python"]},
    )
    assert result == {"matches": [], "rejected_count": 1}


def test_R1_withholds_matches_when_profile_or_requirements_are_empty():
    """Missing evidence in the source data must not force a recommendation."""
    match = {"job_id": "J1", "score": 100, "evidence": "Perfect match"}
    assert filter_supported_matches([match], [{"job_id": "J1", "requirements": ["Python"]}], {})["matches"] == []
    assert filter_supported_matches([match], [{"job_id": "J1", "requirements": []}], {"skills": ["Python"]})["matches"] == []


def test_R1_withholds_duplicate_unknown_or_empty_evidence_rows():
    """Do not promote duplicate scores, invented jobs or empty explanations."""
    rows = [
        {"job_id": "J1", "score": 80, "evidence": "Python"},
        {"job_id": "J1", "score": 99, "evidence": "Conflicting duplicate"},
        {"job_id": "UNKNOWN", "score": 100, "evidence": "Python"},
        {"job_id": "J2", "score": 85, "evidence": " "},
    ]
    jobs = [{"job_id": "J1", "requirements": ["Python"]}, {"job_id": "J2", "requirements": ["SQL"]}]
    result = filter_supported_matches(rows, jobs, {"skills": ["Python", "SQL"]})
    assert result == {"matches": [], "rejected_count": 4}
