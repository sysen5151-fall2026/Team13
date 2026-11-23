"""Chapter 11 Part B: the selected ALT.1 scorer is the default."""
import llm_model_service
from job_posting_source import get_job_listings
from resume_profile import get_candidate_profile


def _request():
    return {"candidate": get_candidate_profile("JS-001"), "jobs": get_job_listings("standard"), "prompt": "unused for offline scoring"}


def test_default_offline_does_not_call_ollama(monkeypatch):
    monkeypatch.delenv("MATCHING_LLM", raising=False)
    def fail_if_called(*args, **kwargs):
        raise AssertionError("Default scorer must not call Ollama")
    monkeypatch.setattr(llm_model_service, "_ask_ollama", fail_if_called)
    response = llm_model_service.evaluate_matches(_request())
    assert response["model"] == "offline-scorer"
    assert len(response["matches"]) == 7
    assert all(0 <= match["score"] <= 100 and match["evidence"].strip() for match in response["matches"])


def test_explicit_ollama_opt_in(monkeypatch):
    monkeypatch.setenv("MATCHING_LLM", "ollama")
    jobs = get_job_listings("standard")
    stub = [{"job_id": job["job_id"], "score": 50, "evidence": "Test evidence"} for job in jobs]
    monkeypatch.setattr(llm_model_service, "_ask_ollama", lambda request: stub)
    response = llm_model_service.evaluate_matches(_request())
    assert response["model"].startswith("ollama:")
    assert response["matches"] == stub


def test_explicit_ollama_failure_uses_existing_fallback(monkeypatch):
    monkeypatch.setenv("MATCHING_LLM", "ollama")
    monkeypatch.setattr(llm_model_service, "_ask_ollama", lambda request: None)
    response = llm_model_service.evaluate_matches(_request())
    assert response["model"] == "offline-scorer"
    assert len(response["matches"]) == 7
