# ADR-0002: Web Interface and Offline Scorer for the A3 Demo

Status: Proposed (pending team review)

Context: The Chapter 8–9 product demo must show the product carrying out A3 Prepare Matching Requests along its second-level IDEF0. The Chapter 1 scaffold deferred the choice of web framework (see docs/prompt-log.md, 2026-09-20). Team members may not all have Ollama and the llama3.1:8b-instruct model installed, and CI has no model.

Decision:
1. Serve the Job Seeker interface with the Python standard library (`http.server`). No web framework and no new runtime dependency.
2. Keep ADR-0001: the LLM / AI Model Service calls local Ollama (`llama3.1:8b-instruct`). When Ollama is not reachable, or `MATCHING_LLM=offline` is set, a deterministic offline scorer with the same response contract (`job_id`, `score`, `evidence`) is used. CI always uses the offline scorer.

Rationale: Standard-library serving keeps `requirements.txt` empty and runs on every team machine. The offline scorer makes tests repeatable and lets the demo run without a model, while the structured matching request sent to the model (flow 5) is the same either way.

What would change this decision: UC.2–UC.6 needing sessions, authentication or templates would justify a framework (for example Flask or FastAPI). The Week 12 trade study may replace the local model with a hosted API (ADR-0001).
