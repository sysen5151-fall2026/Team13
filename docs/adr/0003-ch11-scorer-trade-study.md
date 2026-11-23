# ADR-0003: Default Scorer Selection after Chapter 11 Trade Study

Status: Proposed — implementation and tests are available on the Chapter 11 and Chapter 12 branches, awaiting reviewed merge into main.

## Context
The X.4 LLM / AI Model Service must provide job IDs, scores (0–100), and supporting evidence. Chapter 11 Part A defined three alternatives: ALT.1 rule-based offline scorer, ALT.2 locally hosted Llama 3.2 3B, and ALT.3 locally hosted Llama 3.1 8B. All were evaluated on JS-001 through JS-003 and J001 through J007.

## Criteria and observed evidence
C1: Top-3 reference overlap. C2: response-contract reliability. C3: median scorer response time. C4: peak memory footprint. C1–C3 were measured for 60 requests per alternative, with schema-constrained local LLM output (20 runs per seeker, 3 seekers). Results:

| Measure | ALT.1 | ALT.2 | ALT.3 |
|---|---:|---:|---:|
| C1 (%) | 88.889 | 77.778 | 88.889 |
| C2 (%) | 100 | 100 | 100 |
| C3 median (s) | ~0 (rounds to zero in summary) | 9.7259 | 24.9531 |
| C4 peak summed process RSS (GiB) | 0.016190 | 0.917511 | 5.189331 |

C4 uses the separate uniform experiment in `benchmarks/chapter11_part_b/results_c4_uniform/summary.csv`. It sums worker and Ollama-related process RSS for all three alternatives. The converted values are 0.0174, 0.9852 and 5.5720 decimal GB. Process RSS is a proxy and does not measure all unified memory. C1 uses three team-judged top-three sets, and the LLM benchmark uses schema-constrained output. These boundaries limit generalization beyond this demonstrator.

The report applies swing weights of 40%, 25%, 25% and 10% to C1–C4, yielding values of 95.56, 80.38 and 64.02. ALT.1 remains first in the five additional weight scenarios and the adverse C4 stress case. A 12-month illustrative scenario at 120,000 requests/year gives total costs of $180.00, $362.62 and $551.51, primarily maintenance opportunity cost. Its assumed power, labor and workload inputs do not constitute measured operating expenditure. Source measurements and objective-function anchors are recorded in the Part A/B report and benchmark files.

## Decision
Select **ALT.1 (rule-based offline)** as the *default* demonstration scorer, pending team review and approval. In the studied test set it matches ALT.3's top-3 overlap with considerably lower latency. Retain local Ollama as an explicit opt-in experiment (`MATCHING_LLM=ollama`) and retain offline fallback on Ollama failure.

## Implementation
In `llm_model_service/__init__.py`, default `MATCHING_LLM` to `offline` instead of `auto`. This makes ALT.1 the default while preserving explicit opt-in Ollama behavior. The existing response contract and A1–A6 architecture are unchanged. Add tests for default offline routing, explicit Ollama routing, and fallback. Execute the existing full regression suite. After review, merge the implementation and decision record by PR.

## Other alternatives and consequences
ALT.2 would require Ollama, downloaded 3B model, and schema-constrained output; it produced lower C1 and higher latency in this sample. ALT.3 requires the 8B model and more resources; it matched ALT.1 on C1 but was considerably slower. A broader test set and comparable memory and lifecycle-cost measurement may motivate reopening this decision.

## Prior ADR relationship
ADR-0001 chose local hosting as the initial approach and named an 8B model; ADR-0002 documented web-interface and offline-fallback support. ADR-0003 proposes a more specific default scorer decision based on measured trade-study evidence; it does **not** renumber or overwrite either prior ADR.
