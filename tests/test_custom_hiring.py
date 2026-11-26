import pytest

from job_seeker_interface.server import dispatch


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    monkeypatch.setenv("MATCHING_LLM", "offline")
    monkeypatch.setenv(
        "MATCHING_PROFILE_STORE",
        str(tmp_path / "profiles.json")
    )


def custom_job():
    return {
        "title": "Supply Chain Analyst",
        "requirements": [
            "Excel", "SQL", "Demand Forecasting"
        ],
        "min_experience_years": 2,
    }


def request(body):
    return dispatch(
        "POST",
        "/api/v1/candidate-recommendations",
        body,
    )


def test_existing_job_matching():
    code, result = request({
        "job_id": "J001",
        "max_results": 3,
    })

    assert code == 200, result


def test_expanded_job_available():
    code, result = request({
        "job_id": "J040",
        "max_results": 3,
    })

    assert code == 200, result


def test_custom_job_matching():
    code, result = request({
        "custom_job": custom_job(),
        "max_results": 5,
    })

    assert code == 200, result


def test_optional_company_and_location():
    job = custom_job()

    assert "company" not in job
    assert "location" not in job

    code, result = request({
        "custom_job": job,
        "max_results": 5,
    })

    assert code == 200, result


def test_blank_optional_fields():
    job = custom_job()
    job["company"] = ""
    job["location"] = ""

    code, result = request({
        "custom_job": job,
        "max_results": 5,
    })

    assert code == 200, result


def test_custom_company_and_location():
    job = custom_job()
    job["company"] = "Demo Manufacturing"
    job["location"] = "Chicago, IL"

    code, result = request({
        "custom_job": job,
        "max_results": 5,
    })

    assert code == 200, result


def test_default_experience_requirement():
    job = custom_job()
    job.pop("min_experience_years")

    code, result = request({
        "custom_job": job
    })

    assert code == 200, result


def test_unknown_existing_job():
    code, result = request({
        "job_id": "UNKNOWN-JOB"
    })

    assert code == 404


def test_missing_job_source():
    code, result = request({})

    assert code == 400


def test_conflicting_job_sources():
    code, result = request({
        "job_id": "J001",
        "custom_job": custom_job(),
    })

    assert code == 400


@pytest.mark.parametrize("value", [0, 11, -1, True, 2.5, "5"])
def test_invalid_max_results(value):
    code, result = request({
        "job_id": "J001",
        "max_results": value,
    })

    assert code == 400


def test_blank_custom_job_title():
    job = custom_job()
    job["title"] = " "

    code, result = request({
        "custom_job": job
    })

    assert code == 400


def test_empty_required_skills():
    job = custom_job()
    job["requirements"] = []

    code, result = request({
        "custom_job": job
    })

    assert code == 400


def test_invalid_skill_type():
    job = custom_job()
    job["requirements"] = "Python, SQL"

    code, result = request({
        "custom_job": job
    })

    assert code == 400


@pytest.mark.parametrize("value", [-1, 51, True, "3"])
def test_invalid_minimum_experience(value):
    job = custom_job()
    job["min_experience_years"] = value

    code, result = request({
        "custom_job": job
    })

    assert code == 400


def test_invalid_custom_job_object():
    code, result = request({
        "custom_job": "Data Analyst"
    })

    assert code == 400


def test_custom_job_does_not_modify_catalog():
    _, before = dispatch(
        "GET", "/api/v1/jobs", {}
    )

    code, result = request({
        "custom_job": custom_job()
    })

    assert code == 200, result

    _, after = dispatch(
        "GET", "/api/v1/jobs", {}
    )

    assert before == after
    assert len(after["jobs"]) == 40


def test_custom_job_does_not_create_profiles():
    _, before = dispatch(
        "GET", "/api/v1/job-seekers", {}
    )

    code, result = request({
        "custom_job": custom_job()
    })

    assert code == 200, result

    _, after = dispatch(
        "GET", "/api/v1/job-seekers", {}
    )

    assert before == after
    assert len(after["job_seekers"]) == 30
