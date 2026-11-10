# Asset: X.4 LLM / AI Model Service (external system). UC.1 steps 7-8.
# Receives [5] Structured Matching Request, returns [6] Match Scores and Supporting Evidence.
#
# Per ADR-0001 the model is local: Ollama running llama3.1:8b-instruct. When Ollama is not
# running (or MATCHING_LLM=offline), a deterministic offline scorer with the same response
# contract is used so the product, the tests and CI all run without a model installed.

from __future__ import annotations

import json
import os
import urllib.request

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.1:8b-instruct")


def _offline_score(candidate: dict, job: dict) -> dict:
    skills = {s.lower() for s in candidate.get("skills") or []}
    required = job.get("requirements") or []
    matched = [r for r in required if r.lower() in skills]
    missing = [r for r in required if r.lower() not in skills]
    prefs = candidate.get("preferences") or {}

    score = 70 * len(matched) / len(required) if required else 35
    if (candidate.get("experience_years") or 0) >= (job.get("min_experience_years") or 0):
        score += 15
    if prefs.get("role") and prefs["role"].lower() in job.get("title", "").lower():
        score += 10
    if prefs.get("location") and prefs["location"].lower() == job.get("location", "").lower():
        score += 5

    parts = []
    if matched:
        parts.append("Matches " + ", ".join(matched))
    if missing:
        parts.append("missing " + ", ".join(missing))
    exp_ok = (candidate.get("experience_years") or 0) >= (job.get("min_experience_years") or 0)
    parts.append(f"{'meets' if exp_ok else 'below'} the {job.get('min_experience_years', 0)}-year experience requirement")
    return {"job_id": job["job_id"], "score": round(min(score, 100)), "evidence": "; ".join(parts) + "."}


def _valid(results, job_ids: set) -> bool:
    return isinstance(results, list) and bool(results) and all(
        isinstance(r, dict) and r.get("job_id") in job_ids and isinstance(r.get("score"), (int, float))
        and isinstance(r.get("evidence"), str)
        for r in results
    )


def _ask_ollama(structured_matching_request: dict) -> list | None:
    body = json.dumps({
        "model": OLLAMA_MODEL, "prompt": structured_matching_request["prompt"],
        "format": "json", "stream": False,
    }).encode()
    req = urllib.request.Request(OLLAMA_URL, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            text = json.loads(resp.read())["response"]
        parsed = json.loads(text)
        if isinstance(parsed, dict):  # models sometimes wrap the list
            parsed = next((v for v in parsed.values() if isinstance(v, list)), None)
        return parsed
    except Exception:
        return None


def evaluate_matches(structured_matching_request: dict) -> dict:
    """Return {"model": <which scorer>, "matches": [{job_id, score, evidence}, ...]}."""
    jobs = structured_matching_request["jobs"]
    if os.environ.get("MATCHING_LLM", "auto") != "offline":
        results = _ask_ollama(structured_matching_request)
        if _valid(results, {j["job_id"] for j in jobs}):
            return {"model": f"ollama:{OLLAMA_MODEL}", "matches": results}
    candidate = structured_matching_request["candidate"]
    return {"model": "offline-scorer", "matches": [_offline_score(candidate, job) for job in jobs]}
