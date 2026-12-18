# TalentMatch | AI Job Matching Platform

SYSEN 5151 · Team 13 · Nuo Chen, Antong Dai, Yixun Zhou and Haoran Li  
[Course repository](https://github.com/sysen5151-fall2026/Team13)

Seekers inspect, compare and rank jobs. Recruiters select an opening or enter temporary criteria to compare candidates. Scores describe matches under the selected scorer. The user makes application and hiring decisions. Only synthetic data belong in this local demonstration.

## Quick start

Use CPython 3.12 (tested with 3.12.16), a terminal and a modern browser. The runtime uses only the Python standard library. Start in the repository root containing app.py. A fresh checkout needs no account, database, key, model or seed command.

```bash
python3 -m venv .venv
source .venv/bin/activate
MATCHING_DATASET=expanded MATCHING_LLM=offline python3 app.py
```

On Windows PowerShell use `py -3.12 -m venv .venv`, then `$env:MATCHING_DATASET="expanded"`, `$env:MATCHING_LLM="offline"` and `.venv\Scripts\python.exe app.py`. Open http://127.0.0.1:8000/ on the same computer. Ctrl+C stops the app. If the port is occupied, use `python3 app.py --port 8001` with the same environment settings and change the browser port.

## Demonstration with unchanged expanded data

1. Open Find Jobs (/seeker). Select Jordan Lee (JS-001), keep saved preferences and soft filters, request three and click Find my matches. The offline order is J001 (100), J003 (85), J013 (85) across 40 eligible jobs. Inspect J001 for Python and SQL. Select two cards and click Compare jobs.
2. Enter Marine Biologist as the preferred role and select the strict role filter. No job qualifies. The summary shows zero evaluated jobs and no model call. Restore the saved preferences and soft filters.
3. Open Find Talent (/employer). Select J001 Data Analyst, request three and click Find candidates. Expect JS-001 (100), JS-004 (100), JS-005 (95). Review candidate evidence and compare two cards. To try temporary criteria use Custom job and enter a title, required skills and experience.
4. Open My Profile (/profile), edit a synthetic profile, save, check it in Find Jobs and reset it to restore the original fixture. Profile changes can affect later results.

## Optional local model

Open the Ollama application on macOS. For a CLI-only install start `ollama serve` in a separate terminal if the service is down. Check the existing installation before downloading anything.

```bash
ollama --version
ollama list
```

Only if llama3.2:3b is absent, run `ollama pull llama3.2:3b` with a network connection. Check the [model page](https://ollama.com/library/llama3.2:3b) and [Meta terms](https://www.llama.com/llama3_2/license/) before use. Weights are separate. Run the following in the repository root after stopping the offline app.

```bash
ollama run llama3.2:3b "Reply with only OK"
python3 tools/collect_ollama.py
MATCHING_DATASET=expanded MATCHING_LLM=ollama OLLAMA_MODEL=llama3.2:3b python3 app.py
```

On macOS, a shortcut after installing the model is `python3 tools/run_ollama.py` from the repository root. It saves the local inventory, starts the application with the explicit 3B tag and opens Find Jobs on the first free port from 8000 to 8010. Use one launch method at a time.

The inventory file records server version, tag and full local digest for the current machine. A tag alone is mutable. The Dec 16 Mac inventory (Python 3.12.7) pins the comparison baseline in ollama-lock.json. Ollama CLI and server 0.40.17, llama3.2:3b, Q4_K_M, 2,019,393,189 bytes. Full model digest follows.

```text
a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72
```

For a baseline comparison, run `python3 tools/check_pin.py` before starting the local demo. It reads the local inventory without downloading models and returns a nonzero exit code on a mismatch. The standard launcher permits other versions. A successful comparison confirms installation only. Check the scorer label on both result pages to establish inference. A fresh pull may resolve to a different digest. Keep this record with run evidence. The explicit model variable overrides the adapter default llama3.1:8b-instruct. The adapter uses localhost:11434/api/generate, a response schema, temperature 0, num_predict 2048 and a 60-second timeout per call. Leave OLLAMA_URL unset for local operation.

Repeat steps 1 and 3. Inspect the scorer label or the response model field. Only ollama:llama3.2:3b confirms that path. A direct OK reply alone does not establish integration. Ranking may differ. The seeker request can use five batches and recruiter matching evaluates candidates individually, so allow more time. If the label is offline-scorer, check the local service, installed tag and timeout. Invalid or incomplete model rows can also trigger fallback. Both workflows suppress mixed-engine rankings. Repeat the request using a single stable scorer.

## Architecture, data and limitations

app.py starts job_seeker_interface/server.py. Browser files are in job_seeker_interface/static/. matching_service handles A1–A6, including assembly, batches, ranking, explanation and operational state. employer_recruiter_console owns candidate scoring. llm_model_service implements the default rules and optional adapter. Offline points come from skills (70), experience (15), role (10) and location (5). Zero required-skill overlap can cause rejection even for a structurally valid high score. For a displayable match, the RM.1 score check also rejects scores above round(70 × required skill coverage + 30), with coverage expressed as a fraction. This bound allows all non-skill bonuses. It may exclude matches based on transferable skills. A passing score does not establish factual accuracy. Inspect evidence before acting.

resume_profile/ and job_posting_source/ supply profiles.json, profiles_extended.json, listings.json and listings_expanded.json. Expanded mode supplies 30 profiles and 40 jobs on a clean copy. Refresh is manual. After changing data validate IDs, skill lists, experience in years, counts, ordering and test expectations. No live feed, identity enforcement, durable operations log or external hiring system is connected. Local edits use profile_updates*.json or MATCHING_PROFILE_STORE. Reset edited seed profiles or use a fresh override path for reproducible checks. Collect the request ID before restarting because A6 history is in memory.

## HTTP API

Use JSON with /api/v1. [Routes](docs/route-table.md) and [OpenAPI](contracts/api-v1.yaml) describe the operations. GET /jobs, /job-seekers and /profiles/JS-001 return the catalog, candidate list and a public profile. Unknown profile IDs return 404. In another terminal with the server running try

```bash
curl -sS -H 'Content-Type: application/json' -d '{"job_seeker_id":"JS-001","max_results":3}' http://127.0.0.1:8000/api/v1/recommendations
curl -sS -H 'Content-Type: application/json' -d '{"job_id":"J001","max_results":3}' http://127.0.0.1:8000/api/v1/candidate-recommendations
```

Check request_id, model and recommendations, including rank, job_id or candidate_id, match_score and evidence. Inspect both HTTP status and error. Invalid seeker input can return HTTP 200 with an error. Conflicting employer inputs return 400. For diagnostic history use GET /api/v1/matching-requests/{request_id}/status.

## Tests and support

Use a separate clean checkout with Python 3.12. The pinned test set is in requirements-lock.txt. Installation requires package access. The standard test suite sets up its own expanded fixtures for relevant cases.

```bash
python3 -m pip install -r requirements-lock.txt
MATCHING_DATASET=standard MATCHING_LLM=offline python3 -X utf8 -m pytest -q
```

The reference suite has 242 tests, including six direct response validation cases and seven controlled checks for partial skill support and mixed scoring. These seven cases use synthetic inputs and require no running model. To simulate an unavailable model on an unused local port, stop the demo and launch the command below, then repeat step 1. Expect offline-scorer and the reference ranks.

```bash
MATCHING_DATASET=expanded MATCHING_LLM=ollama OLLAMA_MODEL=llama3.2:3b OLLAMA_URL=http://127.0.0.1:1/api/generate python3 app.py
```

For support, give the Team 13 maintainer the commit, mode, request ID and redacted symptoms. Recheck both workflows on dependency or fixture changes. At retirement stop the app, remove unneeded local profile edits, exports, logs, caches and the virtual environment under the team's retention rules. Keep approved evidence separately. Remove model files only with the machine owner's agreement after checking for other consumers.

## Engineering records

- [Routes and use cases](docs/route-table.md) and [pilot scope](SPEC.md)
- [Requirements, modules and tests](docs/implementation_trace.csv), [function locations](docs/function_map.csv) and [A3 interface trace](docs/traceability.md)
- [Development record](docs/development-log.md) and [prompt log](docs/prompt-log.md)
- [Chapter 10 timing experiments](benchmarks/chapter10_part_c/README.md), [Chapter 11 scorer decision](docs/adr/0003-ch11-scorer-trade-study.md) and [risk controls](docs/risks.md)

The benchmark folders preserve earlier experiments with their own fixtures and environments. Use a separate working copy for benchmark reruns to preserve the original measurements. The expanded demo and the regression suite above are independent of those experiments.

The function map covers A0, six first-level functions, 24 second-level functions and five A3.3 children. Status describes pilot functionality. Parent status does not certify all child requirements. The 29 implemented functions include local substitutes for external data. Six functions are partial and A6.5 has no review interface.

## Optional administrator extension (local demo)

This increment is based on `dafa6b5`; original matching algorithms and historical experiment results are unchanged. Enable it explicitly on macOS/Linux:

```sh
export MATCHING_ADMIN_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(24))')"
export MATCHING_ADMIN_DB="$PWD/admin_state.sqlite3"
printf '%s\n' "$MATCHING_ADMIN_TOKEN"
python app.py
```

Open http://127.0.0.1:8000/admin and enter the printed token. Generate a recommendation in the seeker workspace, then refresh operational review and privacy audit. Disable seeker matching, save, and verify a new web recommendation is denied; restore the policy afterward. Restart with the same database to retain records. Keep the token private and use synthetic data only. The extension is disabled without the environment token. It controls selected HTTP operations, not all direct Python calls or production user identity; logs cover existing A6 instrumentation, not every profile access. Do not commit the database or token.

Run `python -m pytest -q tests/test_admin_extension.py` and `python -m pytest -q` after installing development dependencies. See `docs/admin-extension.md` for evidence and limitations.
