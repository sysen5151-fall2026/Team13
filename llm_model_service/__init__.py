# Asset: X.4 LLM / AI Model Service (external system). UC.1 steps 7-8.
# Receives [5] Structured Matching Request, returns [6] Match Scores and Supporting Evidence.
#
# ADR-0003 (proposed): ALT.1 offline scoring is the default for the demo.
# Set MATCHING_LLM=ollama to explicitly opt into the local Ollama model.
# If Ollama fails, the existing offline fallback remains in place.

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
    if not isinstance(results, list) or not results or len(results) != len(job_ids):
        return False
    seen = set()
    for row in results:
        if not isinstance(row, dict):
            return False
        job_id = row.get("job_id")
        if not isinstance(job_id, str) or job_id not in job_ids or job_id in seen:
            return False
        score = row.get("score")
        if type(score) not in (int, float) or not 0 <= score <= 100:
            return False
        evidence = row.get("evidence")
        if not isinstance(evidence, str) or not evidence.strip():
            return False
        seen.add(job_id)
    return True


def _ask_ollama(structured_matching_request: dict) -> list | None:
    ids = [job["job_id"] for job in structured_matching_request["jobs"]]
    if not ids:
        return None
    schema = {
        "type": "array", "minItems": len(ids), "maxItems": len(ids),
        "items": {
            "type": "object",
            "required": ["job_id", "score", "evidence"],
            "properties": {
                "job_id": {"type": "string", "enum": ids},
                "score": {"type": "number", "minimum": 0, "maximum": 100},
                "evidence": {"type": "string", "minLength": 1},
            },
            "additionalProperties": False,
        },
    }
    prompt = (structured_matching_request["prompt"]
              + "\nReturn one result for each job, in this order: "
              + ", ".join(ids) + ". Use each ID exactly once.")
    body = json.dumps({
        "model": OLLAMA_MODEL, "prompt": prompt, "format": schema,
        "stream": False, "options": {"temperature": 0, "num_predict": 2048},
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
    if os.environ.get("MATCHING_LLM", "offline").lower() in {"ollama", "auto"}:
        results = _ask_ollama(structured_matching_request)
        if _valid(results, {j["job_id"] for j in jobs}):
            return {"model": f"ollama:{OLLAMA_MODEL}", "matches": results}
    candidate = structured_matching_request["candidate"]
    return {"model": "offline-scorer", "matches": [_offline_score(candidate, job) for job in jobs]}
