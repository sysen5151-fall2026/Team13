from pathlib import Path

import pytest
import yaml

import llm_model_service

from openapi_spec_validator import validate_spec
from openapi_schema_validator import OAS30Validator
from jsonschema import RefResolver

from job_seeker_interface.server import dispatch


ROOT = Path(__file__).resolve().parents[1]

SPEC = yaml.safe_load(
    (ROOT / "contracts/api-v1.yaml").read_text()
)


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    monkeypatch.setenv("MATCHING_LLM", "offline")
    monkeypatch.setenv(
        "MATCHING_PROFILE_STORE",
        str(tmp_path / "profiles.json")
    )


def resolve(node):
    if "$ref" not in node:
        return node

    ref = node["$ref"]

    assert ref.startswith("#/")

    target = SPEC

    for key in ref[2:].split("/"):
        target = target[key]

    return target


def validate_payload(payload, schema):
    validator = OAS30Validator(
        schema,
        resolver=RefResolver.from_schema(SPEC),
    )

    errors = sorted(
        validator.iter_errors(payload),
        key=lambda e: str(list(e.path)),
    )

    assert not errors, "\n".join(
        f"{list(e.path)}: {e.message}"
        for e in errors
    )


def validate_response(
    method,
    route,
    actual_path=None,
    body=None,
    expected_status=200,
):
    code, result = dispatch(
        method.upper(),
        actual_path or route,
        body or {},
    )

    assert code == expected_status, result

    operation = SPEC["paths"][route][method.lower()]

    response = resolve(
        operation["responses"][str(code)]
    )

    schema = response[
        "content"
    ]["application/json"]["schema"]

    validate_payload(result, schema)

    return result


def sample_profile():
    return {
        "name": "Contract Test Candidate",
        "skills": ["Python", "SQL"],
        "experience_years": 3,
        "preferences": {
            "role": "Data Analyst",
            "location": "Remote",
        },
    }


def test_openapi_document_valid():
    validate_spec(SPEC)


def test_job_catalog_response():
    validate_response("GET", "/api/v1/jobs")


def test_candidate_catalog_response():
    validate_response("GET", "/api/v1/job-seekers")


def test_get_profile_response():
    validate_response(
        "GET",
        "/api/v1/profiles/{profile_id}",
        actual_path="/api/v1/profiles/JS-001",
    )


def test_create_profile_response():
    validate_response(
        "POST",
        "/api/v1/profiles",
        body=sample_profile(),
    )


def test_update_profile_response():
    validate_response(
        "POST",
        "/api/v1/profiles/{profile_id}",
        actual_path="/api/v1/profiles/JS-001",
        body=sample_profile(),
    )


def test_reset_profile_response():
    validate_response(
        "POST",
        "/api/v1/profiles/{profile_id}/reset",
        actual_path="/api/v1/profiles/JS-001/reset",
    )


def test_standard_recommendation_response(monkeypatch):
    monkeypatch.setenv("MATCHING_DATASET", "standard")

    validate_response(
        "POST",
        "/api/v1/recommendations",
        body={
            "job_seeker_id": "JS-001",
            "max_results": 3,
            "listing_feed": "standard",
        },
    )


def test_expanded_recommendation_response():
    validate_response(
        "POST",
        "/api/v1/recommendations",
        body={
            "job_seeker_id": "JS-001",
            "max_results": 5,
            "listing_feed": "expanded",
        },
    )


def test_filtered_recommendation_response():
    validate_response(
        "POST",
        "/api/v1/recommendations",
        body={
            "job_seeker_id": "JS-001",
            "preferred_location": "Remote",
            "strict_location": True,
        },
    )


def test_empty_recommendation_response():
    validate_response(
        "POST",
        "/api/v1/recommendations",
        body={
            "job_seeker_id": "JS-001",
            "preferred_location": "Unknown Location",
            "strict_location": True,
        },
    )


def test_incomplete_batch_response(monkeypatch):
    original = llm_model_service.evaluate_matches
    calls = {"count": 0}

    def fail_one_batch(structured):
        calls["count"] += 1

        if calls["count"] == 3:
            raise RuntimeError("Simulated failure")

        return original(structured)

    monkeypatch.setattr(
        llm_model_service,
        "evaluate_matches",
        fail_one_batch,
    )

    result = validate_response(
        "POST",
        "/api/v1/recommendations",
        body={"job_seeker_id": "JS-001"},
    )

    assert result["evaluation_warning"] == (
        "incomplete_evaluation"
    )


def test_mixed_model_response(monkeypatch):
    original = llm_model_service.evaluate_matches
    calls = {"count": 0}

    def mixed_model(structured):
        calls["count"] += 1
        response = original(structured)

        if calls["count"] == 3:
            response["model"] = "simulated-other-model"

        return response

    monkeypatch.setattr(
        llm_model_service,
        "evaluate_matches",
        mixed_model,
    )

    result = validate_response(
        "POST",
        "/api/v1/recommendations",
        body={"job_seeker_id": "JS-001"},
    )

    assert result["evaluation_warning"] == (
        "mixed_scoring_models"
    )


def test_employer_existing_job_response():
    validate_response(
        "POST",
        "/api/v1/candidate-recommendations",
        body={
            "job_id": "J001",
            "max_results": 5,
        },
    )


def test_employer_custom_job_response():
    validate_response(
        "POST",
        "/api/v1/candidate-recommendations",
        body={
            "custom_job": {
                "title": "Supply Chain Analyst",
                "requirements": [
                    "Excel", "SQL", "Demand Forecasting"
                ],
                "min_experience_years": 2,
            },
            "max_results": 5,
        },
    )


def test_employer_empty_response():
    result = validate_response(
        "POST",
        "/api/v1/candidate-recommendations",
        body={
            "custom_job": {
                "title": "Demo Specialist",
                "requirements": [
                    "Unique Nonexistent Skill"
                ],
            },
        },
    )

    assert result["recommendations"] == []


def test_a3_validation_response():
    validate_response(
        "POST",
        "/api/v1/matching-requests/validate",
        body={"job_seeker_id": "JS-001"},
    )


def test_a3_validation_error_response():
    validate_response(
        "POST",
        "/api/v1/matching-requests/validate",
        body={},
        expected_status=422,
    )


def test_a3_assembly_and_construction():
    validated = validate_response(
        "POST",
        "/api/v1/matching-requests/validate",
        body={"job_seeker_id": "JS-001"},
    )

    monkeypatch_placeholder = None

    assembled = validate_response(
        "POST",
        "/api/v1/matching-requests/assemble",
        body={
            "validated_recommendation_request": validated,
        },
    )

    # A3.3 has an eight-job capacity.
    # Use a bounded subset for this interface test.
    assembled["jobs"] = assembled["jobs"][:8]

    validate_response(
        "POST",
        "/api/v1/matching-requests/construct",
        body={
            "assembled_matching_information": assembled,
        },
    )


def test_a6_status_history_response():
    result = validate_response(
        "POST",
        "/api/v1/recommendations",
        body={"job_seeker_id": "JS-001"},
    )

    request_id = result["request_id"]

    validate_response(
        "GET",
        "/api/v1/matching-requests/{request_id}/status",
        actual_path=(
            f"/api/v1/matching-requests/"
            f"{request_id}/status"
        ),
    )


def test_nonapplicable_recovery_response():
    result = validate_response(
        "POST",
        "/api/v1/matching-requests/{request_id}/recovery",
        actual_path=(
            "/api/v1/matching-requests/"
            "TEST-REQUEST/recovery"
        ),
        body={
            "request_id": "DIFFERENT-REQUEST",
            "action": "rebuild_with_job_limit",
            "max_jobs": 8,
        },
    )

    assert result["recovery_execution_control"] is None
