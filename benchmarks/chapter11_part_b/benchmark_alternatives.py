"""Team 13 / SYSEN 5151 Chapter 11 Part B: X.4 scorer comparison.
Run at repository root: python3 benchmarks/chapter11_part_b/benchmark_alternatives.py --runs 1
Part A specifies JS-001..003, standard feed J001..007, C1..C4, 20 repeats.
No changes to application scorer or automatic fallback. Requires local Ollama for ALT.2/3.
"""
from __future__ import annotations
import argparse
import csv
import os
import json
import math
import platform
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from job_posting_source import get_job_listings
from resume_profile import get_candidate_profile
from matching_service.prepare_matching_requests import prepare_matching_requests

REFERENCES = {"JS-001": ["J001", "J003", "J006"], "JS-002": ["J002", "J004", "J007"], "JS-003": ["J005", "J007", "J003"]}
MODELS = {"ALT.1": "offline", "ALT.2": "llama3.2:3b", "ALT.3": "llama3.1:8b"}

def construct_inputs():
    jobs = get_job_listings("standard")
    if len(jobs) != 7 or {x["job_id"] for x in jobs} != {f"J{i:03}" for i in range(1, 8)}:
        raise RuntimeError("Standard feed no longer matches Part A J001-J007; stop and reconcile with Part A")
    requests = {}
    for seeker in REFERENCES:
        profile = get_candidate_profile(seeker)
        if not profile:
            raise RuntimeError(f"Missing profile {seeker}")
        a3 = prepare_matching_requests(
            {"job_seeker_id": seeker, "request_id": f"CH11-{seeker}", "max_results": 3},
            {"candidate_profile": profile, "authorized_job_seeker_id": seeker}, jobs,
        )
        request = a3["structured_matching_request"]
        if request is None:
            raise RuntimeError(f"A3 failed for {seeker}: {a3['matching_request_status'][-1]}")
        requests[seeker] = request
    return requests

def normalize_response(value):
    if isinstance(value, dict):
        if isinstance(value.get("matches"), list):
            return value["matches"]
        lists = [v for v in value.values() if isinstance(v, list)]
        if len(lists) == 1:
            return lists[0]
    return value

def validate(results, job_ids):
    if not isinstance(results, list) or len(results) != len(job_ids):
        return False, "wrong_result_count_or_type"
    seen = set()
    for item in results:
        if not isinstance(item, dict):
            return False, "non_object_result"
        jid = item.get("job_id")
        if jid not in job_ids or jid in seen:
            return False, "unknown_or_duplicate_job_id"
        seen.add(jid)
        score = item.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0 <= score <= 100:
            return False, "invalid_score"
        if not isinstance(item.get("evidence"), str) or not item["evidence"].strip():
            return False, "empty_or_invalid_evidence"
    return True, ""

STRICT_SUFFIX = """
OUTPUT CONTRACT (mandatory):
Score EVERY job in the provided jobs list, including low-matching jobs.
Return exactly seven results: one for each of J001, J002, J003, J004, J005, J006, J007.
Return only a JSON ARRAY, not a single object and not an object wrapping an array.
Each array element must have exactly these fields: job_id (string), score (number 0 to 100), evidence (nonempty string).
Every job_id must occur exactly once. Do not select only the best jobs. No markdown or explanation outside the JSON array.
"""

SCHEMA = {
    "type": "array", "minItems": 7, "maxItems": 7,
    "items": {"type": "object", "required": ["job_id", "score", "evidence"],
              "properties": {
                  "job_id": {"type": "string", "enum": [f"J{i:03}" for i in range(1, 8)]},
                  "score": {"type": "number", "minimum": 0, "maximum": 100},
                  "evidence": {"type": "string", "minLength": 1}},
              "additionalProperties": False}
}

def ollama_call(model, request, timeout, prompt_mode="original"):
    prompt = request["prompt"]
    if prompt_mode in ("strict", "schema"):
        prompt += "\n\n" + STRICT_SUFFIX
    payload = {"model": model, "prompt": prompt, "format": "json", "stream": False,
               "options": {"temperature": 0, "num_predict": 2048}, "keep_alive": "10m"}
    if prompt_mode == "schema":
        payload["format"] = SCHEMA
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate", json.dumps(payload).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        content = json.loads(response.read())
    return normalize_response(json.loads(content["response"]))

def offline_call(request):
    from llm_model_service import _offline_score
    return [_offline_score(request["candidate"], job) for job in request["jobs"]]

def runner_rss_gb():
    """Approx Ollama runner process RSS on macOS/Linux; not total system memory."""
    try:
        output = subprocess.check_output(["ps", "-axo", "rss=,command="], text=True, timeout=3)
        values = []
        for row in output.splitlines():
            parts = row.strip().split(None, 1)
            if len(parts) == 2 and ("ollama runner" in parts[1].lower() or ("ollama_llama_server" in parts[1].lower() or "llama-server" in parts[1].lower())):
                values.append(int(parts[0]) / (1024**2))  # ps rss KB -> GiB
        return max(values) if values else None
    except Exception:
        return None

def timed_call(alt, request, timeout, prompt_mode="original"):
    samples = []
    stop = threading.Event()
    def monitor():
        while not stop.is_set():
            val = runner_rss_gb()
            if val is not None:
                samples.append(val)
            stop.wait(0.2)
    thread = threading.Thread(target=monitor, daemon=True) if alt != "ALT.1" else None
    if thread: thread.start()
    start = time.perf_counter()
    result, err = None, ""
    try:
        result = offline_call(request) if alt == "ALT.1" else ollama_call(MODELS[alt], request, timeout, prompt_mode)
    except Exception as exc:
        err = f"{type(exc).__name__}: {str(exc)[:180]}"
    duration = time.perf_counter() - start
    if thread:
        stop.set()
        thread.join(timeout=3)
    return result, duration, max(samples) if samples else None, err

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=20, help="Measured repeats per seeker per alternative (Part A: 20)")
    parser.add_argument("--output", default="benchmarks/chapter11_part_b/results")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--prompt-mode", choices=["original", "strict", "schema"], default="original",
                        help="Original A3 prompt or an explicitly improved strict-output experimental prompt")
    parser.add_argument("--alternatives", nargs="+", choices=list(MODELS), default=list(MODELS),
                        help="Only run selected alternatives, e.g. --alternatives ALT.2")
    parser.add_argument("--seekers", nargs="+", choices=list(REFERENCES), default=list(REFERENCES),
                        help="Only run selected seekers, e.g. --seekers JS-001")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be >=1")
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    requests = construct_inputs()
    if args.prompt_mode == "schema":
        print("Testing with Ollama structured JSON Schema (experimental; distinct from original-prompt baseline)")
    rows = []
    raw_path = out / "raw_results.csv"
    columns = ["alternative", "model", "job_seeker_id", "run", "latency_s", "valid", "error", "top3_ids", "top3_overlap", "top2_overlap", "ollama_runner_rss_gib", "raw_response"]
    with raw_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
    for alt in args.alternatives:
        model = MODELS[alt]
        print(f"\n{alt}: {model}", flush=True)
        # Prewarm both Ollama models before measured runs; count no warmup as a measurement.
        if alt != "ALT.1":
            print("  warming model (not counted)...", flush=True)
            _, _, _, err = timed_call(alt, requests["JS-001"], args.timeout, args.prompt_mode)
            if err:
                print(f"  WARNING warmup failed: {err}", flush=True)
        for seeker in args.seekers:
            request = requests[seeker]
            job_ids = {j["job_id"] for j in request["jobs"]}
            for run in range(1, args.runs + 1):
                result, sec, rss, err = timed_call(alt, request, args.timeout, args.prompt_mode)
                valid, reason = validate(result, job_ids)
                ranking = sorted(result, key=lambda r: r["score"], reverse=True) if valid else []
                top3 = [r["job_id"] for r in ranking[:3]]
                top2 = top3[:2]
                ref = REFERENCES[seeker]
                rows.append({"alternative": alt, "model": model, "job_seeker_id": seeker, "run": run,
                             "latency_s": round(sec, 6), "valid": int(valid), "error": err or reason,
                             "top3_ids": "|".join(top3),
                             "top3_overlap": len(set(top3) & set(ref))/3 if valid else "",
                             "top2_overlap": len(set(top2) & set(ref[:2]))/2 if valid else "",
                             "ollama_runner_rss_gib": round(rss, 4) if rss is not None else "",
                             "raw_response": json.dumps(result, ensure_ascii=False) if result is not None else ""})
                with raw_path.open("a", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=columns)
                    writer.writerow(rows[-1])
                print(f"  {seeker} {run}/{args.runs}: {'PASS' if valid else 'FAIL'} {sec:.2f}s", flush=True)
    summaries = []
    for alt in args.alternatives:
        model = MODELS[alt]
        subset = [r for r in rows if r["alternative"] == alt]
        valid = [r for r in subset if r["valid"]]
        mem = [r["ollama_runner_rss_gib"] for r in subset if r["ollama_runner_rss_gib"] != ""]
        summaries.append({"alternative":alt, "model":model, "requests": len(subset),
                          "C1_top3_overlap_pct_valid_only": round(100*statistics.mean(r["top3_overlap"] for r in valid), 3) if valid else "",
                          "top2_overlap_pct_valid_only": round(100*statistics.mean(r["top2_overlap"] for r in valid), 3) if valid else "",
                          "C2_reliability_pct": round(100*len(valid)/len(subset),3),
                          "C3_median_s": round(statistics.median(r["latency_s"] for r in subset),4),
                          "C4_runner_peak_rss_gib": round(max(mem),4) if mem else "NOT_MEASURED",
                          "valid_count": len(valid)})
    with (out/"summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summaries[0]))
        writer.writeheader(); writer.writerows(summaries)
    metadata = {"method": "Part A Tables 3-5; X.4 only", "runs_per_seeker": args.runs, "prompt_mode": args.prompt_mode, "alternatives": args.alternatives, "seekers": args.seekers, "timeout_seconds": args.timeout,
                "host": platform.platform(), "python": sys.version.split()[0],
                "notes": ["No automatic fallback: invalid LLM outputs counted as invalid", 
                          "C1 computed on valid responses only; C2 includes failures", 
                          "C3 includes timeouts/errors and excludes request preparation", 
                          "C4 runner RSS is a proxy; ALT.1 / peak total hardware footprint must be recorded separately", 
                          "Reference top-3 are team judgments pending approval", 
                          "Temperature zero, one warmup call/model not counted",
                          "Strict/schema prompts are separate experimental configurations; do not merge with original-prompt baseline", 
                          "Resource RSS is resident process memory, not compressed memory or model download size"]}
    (out/"metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print("\nSummary:")
    for r in summaries: print(r)
    print(f"\nSaved: {out.resolve()}")
if __name__ == "__main__": main()
