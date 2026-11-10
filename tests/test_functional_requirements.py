"""Functional requirement tests for A3 Prepare Matching Requests (1.1.3 Matching Request Subsystem).

Each test is named after the requirement it verifies: test_<requirement id>_<what is checked>.
Requirement IDs are the Innoslate IDs (system: 1.4.3; component: MRS.x.y.z).
Rows linking each test to its function and module are in docs/traceability.md.
"""

from __future__ import annotations

import os

os.environ["MATCHING_LLM"] = "offline"   # tests never depend on a running model

import pytest

import llm_model_service
from matching_service import get_ranked_recommendations
from matching_service import a6_monitor_and_support_platform_operations as a6
from matching_service.a1_manage_candidate_and_job_information import get_candidate_and_job_information
from matching_service.a2_retrieve_job_listings import retrieve_job_listings
from matching_service.prepare_matching_requests import (
    MatchingRequestError,
    apply_recovery_instructions,
    assemble_matching_information,
    construct_structured_matching_requests,
    prepare_matching_requests,
    receive_recommendation_requests,
    report_matching_request_status,
)
from matching_service.prepare_matching_requests.flows import AI_REQUEST_SCHEMA


@pytest.fixture
def seeker_inputs():
    """Boundary inputs [2] and [4] for job seeker JS-001."""
    return get_candidate_and_job_information("JS-001"), retrieve_job_listings("standard")


@pytest.fixture
def assembled(seeker_inputs):
    info, listings = seeker_inputs
    validated = receive_recommendation_requests({"job_seeker_id": "JS-001", "request_id": "REQ-T1"})
    return assemble_matching_information(validated, info, listings)


# ---------------- System functional requirement for the parent function ----------------

def test_1_4_3_platform_prepares_matching_requests():
    """1.4.3 The AI Job Matching Platform shall prepare Matching Requests (UC.1 end to end)."""
    result = get_ranked_recommendations({"job_seeker_id": "JS-001", "max_results": 3})
    final = result["a3_attempts"][-1]
    assert final["structured_matching_request"]["schema"] == AI_REQUEST_SCHEMA
    assert len(result["recommendations"]) == 3


# ---------------- Input requirements ----------------

def test_MRS_1_1_1_accepts_recommendation_request():
    validated = receive_recommendation_requests({"job_seeker_id": "JS-001", "max_results": 5})
    assert validated["job_seeker_id"] == "JS-001"
    assert validated["max_results"] == 5
    assert validated["request_id"].startswith("REQ-")


def test_MRS_1_1_2_accepts_candidate_and_job_information(assembled):
    assert assembled["candidate"]["skills"] == ["Python", "SQL", "Data Analysis", "Tableau", "Statistics"]


def test_MRS_1_1_3_accepts_current_job_listings(assembled):
    assert {job["job_id"] for job in assembled["jobs"]} == {f"J00{i}" for i in range(1, 8)}


def test_MRS_1_1_4_accepts_recovery_instructions():
    control = apply_recovery_instructions(
        {"request_id": "REQ-T1", "action": "rebuild_with_job_limit", "max_jobs": 5}, "REQ-T1"
    )
    assert control == {"request_id": "REQ-T1", "action": "rebuild_with_job_limit", "max_jobs": 5}


# ---------------- Output requirements ----------------

def test_MRS_1_2_1_provides_structured_matching_request(assembled):
    request = construct_structured_matching_requests(assembled)
    assert request["request_id"] == "REQ-T1"
    assert request["jobs"] and request["prompt"]


def test_MRS_1_2_2_provides_status_to_operations_monitoring(seeker_inputs):
    info, listings = seeker_inputs
    result = prepare_matching_requests({"job_seeker_id": "JS-001", "request_id": "REQ-T2"}, info, listings)
    a6.record_status(result["matching_request_status"])
    stages = [s["stage"] for s in a6.status_history("REQ-T2")]
    assert stages == ["A3.1 receive", "A3.2 assemble", "A3.3 construct"]


# ---------------- Interface requirement ----------------

def test_MRS_1_3_5_interfaces_with_ai_service(assembled):
    request = construct_structured_matching_requests(assembled)
    response = llm_model_service.evaluate_matches(request)
    assert {m["job_id"] for m in response["matches"]} == {job["job_id"] for job in request["jobs"]}
    assert all(0 <= m["score"] <= 100 and m["evidence"] for m in response["matches"])


# ---------------- Functional requirements (one per second-level function) ----------------

def test_MRS_1_4_1_validates_request_before_assembly(seeker_inputs):
    info, listings = seeker_inputs
    with pytest.raises(MatchingRequestError) as err:
        receive_recommendation_requests({"job_seeker_id": "JS-001", "max_results": 50})
    assert err.value.stage == "A3.1 receive"
    result = prepare_matching_requests({"job_seeker_id": ""}, info, listings)
    assert "4.1 Assembled Matching Information" not in result["internal_flows"]   # never reached A3.2
    assert result["structured_matching_request"] is None


def test_MRS_1_4_2_assembles_only_authorized_information(seeker_inputs):
    info, listings = seeker_inputs
    other = receive_recommendation_requests({"job_seeker_id": "JS-002"})
    with pytest.raises(MatchingRequestError) as err:
        assemble_matching_information(other, info, listings)    # JS-001's profile for JS-002's request
    assert err.value.failure_category == "unauthorized_profile"


def test_MRS_1_4_3_constructs_request_in_agreed_structure(assembled):
    request = construct_structured_matching_requests(assembled)
    assert request["schema"] == AI_REQUEST_SCHEMA
    assert set(request) == {"schema", "request_id", "task", "candidate", "jobs", "response_format", "prompt"}
    assert set(request["response_format"]["items"]) == {"job_id", "score", "evidence"}


def test_MRS_1_4_4_reports_request_identity_stage_and_state():
    status = report_matching_request_status("REQ-T3", "A3.3 construct", "completed")
    assert status == {"request_id": "REQ-T3", "stage": "A3.3 construct", "state": "completed"}


def test_MRS_1_4_5_applies_recovery_only_to_identified_request():
    instruction = {"request_id": "REQ-OTHER", "action": "rebuild_with_job_limit", "max_jobs": 5}
    assert apply_recovery_instructions(instruction, "REQ-T4") is None
    assert apply_recovery_instructions({"request_id": "REQ-T4", "action": "delete_everything"}, "REQ-T4") is None


# ---------------- Flowed-down system-wide requirements ----------------

def test_MRS_2_1_1_prepares_at_least_99_percent_of_valid_requests():
    """Apportioned from system 2.1.1: >= 99% of valid pilot requests are prepared."""
    seekers = ["JS-001", "JS-002", "JS-003"]
    feeds = ["standard", "extended"]   # extended feed exercises the recovery path
    runs = [get_ranked_recommendations({"job_seeker_id": seekers[i % 3], "max_results": 1 + i % 10}, feeds[i % 2])
            for i in range(100)]
    prepared = sum(1 for r in runs if r["a3_attempts"][-1]["structured_matching_request"] is not None)
    assert prepared / len(runs) >= 0.99


def test_MRS_2_1_2_failure_status_includes_category(seeker_inputs):
    info, _ = seeker_inputs
    result = prepare_matching_requests({"job_seeker_id": "JS-001", "request_id": "REQ-T5"}, info, retrieve_job_listings("extended"))
    failed = result["matching_request_status"][-1]
    assert failed["state"] == "failed"
    assert failed["request_id"] == "REQ-T5" and failed["stage"] == "A3.3 construct"
    assert failed["failure_category"] == "request_too_large"


def test_MRS_2_1_3_excludes_personal_data_from_ai_request(assembled):
    request = construct_structured_matching_requests(assembled)
    text = str(request)
    for personal in ("Jordan Lee", "jordan.lee@example.com", "607-555-0101"):
        assert personal not in text
    assert set(request["candidate"]) == {"skills", "experience_years", "preferences"}
