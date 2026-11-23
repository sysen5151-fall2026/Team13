# ADR-0003: Default Scorer Selection after Chapter 11 Trade Study

Status: Proposed — requires team approval and reviewed merge

## Context
The X.4 LLM / AI Model Service must provide job IDs, scores (0–100), and supporting evidence. Chapter 11 Part A defined three alternatives: ALT.1 rule-based offline scorer, ALT.2 locally hosted Llama 3.2 3B, and ALT.3 locally hosted Llama 3.1 8B. All were evaluated on JS-001 through JS-003 and J001 through J007.

## Criteria and observed evidence
C1: Top-3 reference overlap. C2: response-contract reliability. C3: median scorer response time. C4: peak memory footprint. C1–C3 were measured for 60 requests per alternative, with schema-constrained local LLM output (20 runs per seeker, 3 seekers). Results:

| Measure | ALT.1 | ALT.2 | ALT.3 |
|---|---:|---:|---:|
| C1 (%) | 88.889 | 77.778 | 88.889 |
| C2 (%) | 100 | 100 | 100 |
| C3 median (s) | ~0 (rounds to zero in summary) | 9.7259 | 24.9531 |
| C4 RSS proxy (GiB) | 0.014145 | 0.6562 | 4.994 |

C4 is **not strictly like-for-like**: ALT.1 is Python-process peak RSS, while ALT.2–3 are sampled Ollama llama-server process RSS; on macOS this does not measure all unified memory use. Consequently C4 value scores are provisional. C1 uses three team-judged top-3 sets; approval and expansion of the reference set are outstanding. The local LLM results use JSON Schema constraints, a distinct experimental configuration from the original application prompt. Swing weights are provisional and need team acceptance, and full life-cycle dollar costs have not been established.

## Decision
Select **ALT.1 (rule-based offline)** as the *default* demonstration scorer, pending team review and approval. In the studied test set it matches ALT.3's top-3 overlap with considerably lower latency. Retain local Ollama as an explicit opt-in experiment (`MATCHING_LLM=ollama`) and retain offline fallback on Ollama failure.

## Implementation
In `llm_model_service/__init__.py`, default `MATCHING_LLM` to `offline` instead of `auto`. This makes ALT.1 the default while preserving explicit opt-in Ollama behavior. The existing response contract and A1–A6 architecture are unchanged. Add tests for default offline routing, explicit Ollama routing, and fallback. Execute the existing full regression suite. After review, merge the implementation and decision record by PR.

## Other alternatives and consequences
ALT.2 would require Ollama, downloaded 3B model, and schema-constrained output; it produced lower C1 and higher latency in this sample. ALT.3 requires the 8B model and more resources; it matched ALT.1 on C1 but was considerably slower. A broader test set and comparable memory and lifecycle-cost measurement may motivate reopening this decision.

## Prior ADR relationship
ADR-0001 chose local hosting as the initial approach and named an 8B model; ADR-0002 documented web-interface and offline-fallback support. ADR-0003 proposes a more specific default scorer decision based on measured trade-study evidence; it does **not** renumber or overwrite either prior ADR.
