import resume_profile
import job_posting_source


def test_standard_candidate_count(monkeypatch, tmp_path):
    monkeypatch.setenv("MATCHING_DATASET", "standard")
    monkeypatch.setenv(
        "MATCHING_PROFILE_STORE",
        str(tmp_path / "profiles.json")
    )
    assert len(resume_profile.list_job_seekers()) == 3


def test_expanded_candidate_count(monkeypatch, tmp_path):
    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    monkeypatch.setenv(
        "MATCHING_PROFILE_STORE",
        str(tmp_path / "profiles.json")
    )
    assert len(resume_profile.list_job_seekers()) == 30


def test_standard_job_count(monkeypatch):
    monkeypatch.setenv("MATCHING_DATASET", "standard")
    assert len(job_posting_source.get_job_listings()) == 7


def test_extended_job_count(monkeypatch):
    monkeypatch.setenv("MATCHING_DATASET", "standard")
    assert len(job_posting_source.get_job_listings("extended")) == 14


def test_expanded_job_count(monkeypatch):
    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    assert len(job_posting_source.get_job_listings()) == 40


def test_unique_candidate_ids(monkeypatch, tmp_path):
    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    monkeypatch.setenv(
        "MATCHING_PROFILE_STORE",
        str(tmp_path / "profiles.json")
    )
    profiles = resume_profile.list_job_seekers()
    ids = [p["job_seeker_id"] for p in profiles]

    assert len(ids) == len(set(ids))
    assert "JS-001" in ids
    assert "JS-030" in ids


def test_unique_job_ids(monkeypatch):
    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    jobs = job_posting_source.get_job_listings()
    ids = [j["job_id"] for j in jobs]

    assert len(ids) == len(set(ids))
    assert "J001" in ids
    assert "J040" in ids


def test_original_jobs_preserved(monkeypatch):
    monkeypatch.setenv("MATCHING_DATASET", "standard")
    original = job_posting_source.get_job_listings()

    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    expanded = job_posting_source.get_job_listings()
    expanded_by_id = {j["job_id"]: j for j in expanded}

    for job in original:
        assert expanded_by_id[job["job_id"]] == job


def test_expanded_job_location_distribution(monkeypatch):
    from collections import Counter

    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    jobs = job_posting_source.get_job_listings()

    assert Counter(j["location"] for j in jobs) == {
        "Remote": 12,
        "New York, NY": 9,
        "Ithaca, NY": 7,
        "Boston, MA": 6,
        "Seattle, WA": 3,
        "Chicago, IL": 3,
    }
