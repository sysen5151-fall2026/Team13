import pytest
import resume_profile

from resume_profile.profile_store import (
    get_profile,
    public_profile,
    create_profile,
    update_profile,
    reset_profile,
)

from matching_service import get_ranked_recommendations


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    monkeypatch.setenv("MATCHING_LLM", "offline")
    monkeypatch.setenv(
        "MATCHING_PROFILE_STORE",
        str(tmp_path / "profiles.json")
    )


def sample_profile():
    return {
        "name": "Test Candidate",
        "skills": ["Python", "SQL"],
        "experience_years": 3,
        "preferences": {
            "role": "Data Analyst",
            "location": "Remote",
        },
    }


def editable_profile(profile_id):
    p = get_profile(profile_id)

    return {
        "name": p["name"],
        "skills": list(p["skills"]),
        "experience_years": p["experience_years"],
        "preferences": dict(p["preferences"]),
    }


def test_load_original_profile():
    p = get_profile("JS-001")

    assert p["name"] == "Jordan Lee"
    assert p["experience_years"] == 3
    assert "Python" in p["skills"]


def test_load_expanded_profile():
    p = get_profile("JS-020")

    assert p["name"] == "Harper Young"
    assert p["experience_years"] == 4
    assert "Figma" in p["skills"]


def test_unknown_profile():
    assert get_profile("UNKNOWN-PROFILE") is None


def test_public_profile_privacy():
    p = public_profile(get_profile("JS-001"))

    assert "email" not in p
    assert "phone" not in p
    assert "skills" in p
    assert "preferences" in p


def test_create_profile():
    p = create_profile(sample_profile())

    assert p["job_seeker_id"].startswith("JS-DEMO-")
    assert p["name"] == "Test Candidate"
    assert len(resume_profile.list_job_seekers()) == 31


def test_created_profile_persists():
    created = create_profile(sample_profile())
    loaded = get_profile(created["job_seeker_id"])

    assert loaded["name"] == created["name"]
    assert loaded["skills"] == created["skills"]
    assert loaded["preferences"] == created["preferences"]


def test_created_profile_ids_unique():
    first = create_profile(sample_profile())
    second = create_profile(sample_profile())

    assert first["job_seeker_id"] != second["job_seeker_id"]
    assert len(resume_profile.list_job_seekers()) == 32


def test_update_profile_skills():
    body = editable_profile("JS-001")
    body["skills"].append("Machine Learning")

    update_profile("JS-001", body)

    assert "Machine Learning" in get_profile("JS-001")["skills"]


def test_update_career_preferences():
    body = editable_profile("JS-001")
    body["preferences"] = {
        "role": "Data Scientist",
        "location": "Boston, MA",
    }

    update_profile("JS-001", body)

    assert get_profile("JS-001")["preferences"] == {
        "role": "Data Scientist",
        "location": "Boston, MA",
    }


def test_update_preserves_private_fields():
    original = get_profile("JS-001")
    body = editable_profile("JS-001")
    body["experience_years"] = 6

    update_profile("JS-001", body)
    updated = get_profile("JS-001")

    assert updated["email"] == original["email"]
    assert updated["phone"] == original["phone"]
    assert updated["experience_years"] == 6


def test_reset_original_profile():
    original = editable_profile("JS-001")
    modified = editable_profile("JS-001")
    modified["experience_years"] = 10

    update_profile("JS-001", modified)
    reset_profile("JS-001")

    assert editable_profile("JS-001") == original


def test_reset_expanded_profile():
    original = editable_profile("JS-020")
    modified = editable_profile("JS-020")
    modified["skills"].append("Python")

    update_profile("JS-020", modified)
    reset_profile("JS-020")

    assert editable_profile("JS-020") == original


def test_blank_name_rejected():
    body = sample_profile()
    body["name"] = " "

    with pytest.raises(ValueError):
        create_profile(body)


def test_empty_skills_rejected():
    body = sample_profile()
    body["skills"] = []

    with pytest.raises(ValueError):
        create_profile(body)


@pytest.mark.parametrize("experience", [-1, 51, True])
def test_invalid_experience_rejected(experience):
    body = sample_profile()
    body["experience_years"] = experience

    with pytest.raises(ValueError):
        create_profile(body)


def test_duplicate_skills_removed():
    body = sample_profile()
    body["skills"] = ["Python", "python", " SQL "]

    p = create_profile(body)

    assert len(p["skills"]) == 2

    assert {
        s.casefold() for s in p["skills"]
    } == {"python", "sql"}


def test_profile_update_affects_matching():
    def job_score():
        result = get_ranked_recommendations(
            {
                "job_seeker_id": "JS-001",
                "max_results": 10,
            },
            listing_feed="expanded",
        )

        outcomes = result[
            "recommendation_insights"
        ]["job_outcomes"]

        return next(
            j["match_score"]
            for j in outcomes
            if j["job_id"] == "J006"
        )

    before = job_score()

    body = editable_profile("JS-001")
    body["skills"].append("Machine Learning")

    update_profile("JS-001", body)

    after = job_score()

    assert before == 67
    assert after == 90
    assert after > before

    reset_profile("JS-001")

    assert job_score() == before


def test_profile_store_isolation(monkeypatch, tmp_path):
    created = create_profile(sample_profile())
    created_id = created["job_seeker_id"]

    monkeypatch.setenv(
        "MATCHING_PROFILE_STORE",
        str(tmp_path / "another_store.json")
    )

    assert get_profile(created_id) is None
    assert len(resume_profile.list_job_seekers()) == 30
