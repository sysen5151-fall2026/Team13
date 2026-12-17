# Product risk register

This register implements the Chapter 12 risk response for the Team 13 demonstrator.
The five risks, their ratings and their original architecture links come from Part C.
The owner of the R1 response and development monitoring is Yixun Zhou.

## Model references and priority

| Risk and model record | Source interaction | Likelihood / impact / score | Product response and residual exposure |
| --- | --- | --- | --- |
| [R1 Inaccurate Job Matching](https://cloud.innoslate.com/cornell/p/619/database/entity/319868) | X4 and UC.1.8 return scores to A4 / UC.1.10 | 4 / 4 / 16 | Selected top risk, tied with R3. RM.1 withholds unsupported potential recommendations before ranking. Exact skill overlap cannot establish overall suitability, resolve ambiguous profiles, or recognize every skill synonym. |
| [R2 Invalid or Incomplete Matching Response](https://cloud.innoslate.com/cornell/p/619/database/entity/319869) | UC.1.9 to UC.1.10 and presentation | 3 / 4 / 12 | Existing offline fallback handles a missing or invalid Ollama result. RM.1 rejects unknown or duplicate IDs, non-finite or out-of-range scores, booleans, and empty evidence before recommendation. |
| [R3 Outdated or Missing Job Listings](https://cloud.innoslate.com/cornell/p/619/database/entity/319870) | X3 and UC.1.4–UC.1.5 | 4 / 4 / 16 | Local fixtures give a reproducible demo feed. Feed freshness and expiration checks need development when a live feed is connected. |
| [R4 Matching Service Unavailability or Excessive Latency](https://cloud.innoslate.com/cornell/p/619/database/entity/319871) | X4 and UC.1.7–UC.1.8 | 3 / 3 / 9 | ALT.1 is the default scorer. Optional Ollama has a 60-second timeout and offline fallback. Real concurrency and remote-service latency remain unmeasured. |
| [R5 Applicant Profile Data Exposure](https://cloud.innoslate.com/cornell/p/619/database/entity/319872) | X1, UC.1.3 and UC.1.6 | 2 / 5 / 10 | A3.2 passes only skills, experience and preferences to the scorer. A6 guardrail records contain a request identifier and counts. Authentication, durable logs and retention need a deployment design. |

Overall impact is the maximum of cost, schedule and technical impact, and the risk
score is likelihood multiplied by overall impact. These are the team's original
ordinal judgments. R1 and R3 both score 16. We prioritize R1 because it directly
affects C1 and the match-output boundary selected for this trade study. The response
is **mitigate**. R1 remains open for review after the control is tested.

## RM.1 guardrail and product mapping

[RM.1 Validate Match Support Before Ranking](https://cloud.innoslate.com/cornell/p/619/database/entity/320000)
mitigates R1 and relates to A4, A6 and UC.1.10 in Innoslate.

`filter_supported_matches` in
`matching_service/a4_process_and_rank_matching_results.py` runs on the ordinary
recommendation path in `matching_service/__init__.py`, after scoring and before
ranking. It first checks the response rows against the jobs supplied in the
request. A row that could meet A4's existing 40-point display threshold must also
have at least one exact, case-insensitive overlap between a stated required skill
and the requesting profile's skills. The score must also fall within the skill-based limit described below. Missing skills or requirements withhold the
match. The product can return fewer results or an empty recommendation list.

The API includes `matching_quality` with the risk ID, rule and rejected count.
A6 records these fields with the request ID and stage. The normal status endpoint
exposes that record. The web page explains when matches have been withheld, and
each displayed recommendation keeps the existing advisory notice.

This is a guardrail against a defined unsupported-match failure. A single matching
skill does not establish the truth of every evidence sentence or validate the
candidate's complete suitability. We therefore retain human review and monitor
matching quality as well as the guardrail tests.

## AI-specific exposure

| Failure mechanism | Connection to risk | Current control and next check |
| --- | --- | --- |
| Well-formed but incorrect model output | R1 | Inject a 100-point UX job for a data analyst. RM.1 must withhold it even though the existing schema validator accepts the response. |
| Model unavailable or slow | R4 | Offline is the selected default. Explicit Ollama experiments keep the timeout and fallback. Test a missing response before a model change. |
| Untrusted job data reaches the prompt | R1, R2 | Job fields remain untrusted data in the prompt. RM.1 independently checks skill support before display. Broader prompt-injection resistance needs adversarial evaluation. |
| Response schema drifts between model versions | R2 | RM.1 checks IDs, numeric bounds, duplicates and evidence. Re-run failure tests after a model or contract change. |
| Ollama/model dependency is abandoned | R4, SR.9 | Keep the deterministic ALT.1 path executable and regression-tested. Review installed model availability and replacement effort before adopting a new dependency. |
| Data leaves the machine through an unintended endpoint | R5 | Offline mode avoids a model network call. An explicit Ollama run uses the configured OLLAMA_URL, so review its destination before using real applicant data. The profile field allowlist still applies. |

## Early monitoring and escalation

Run the complete test suite and the three standard seeker fixtures before each
demo and after changing the scorer, model, job data, profile assembly, response
contract or matching rules. The existing GitHub workflow also runs tests on pushes
and pull requests.

| Signal | Review trigger | Action and model tracking |
| --- | --- | --- |
| Unsupported recommendation reaches the API result, or an RM.1 test fails | Any occurrence | Hold the demonstration/release candidate, inspect the failing fixture and update the response evidence under RM.1. Keep R1 open. |
| A6 rejected count | Any new rejection on a fixed fixture, or a changed pattern of rejections | Review by request ID and compare the raw flow-6 response with the source job/profile. Do not log raw applicant data in the guardrail status. |
| C1 scorer top-three overlap on the fixed standard fixtures | Falls below Part B's 8/9 baseline | Inspect the changed scoring behavior and reference judgments. C1 is measured before the 40-point presentation threshold, as in Part B. |
| Profile/job/model or matching-rule change | Every change | Recheck R1's caused-by elements and RM.1's implementation links. Record test run/commit and review notes in the risk entity. |

Reassess likelihood and impact with the team after reviewing failures or broader
pilot evidence. A passing unit test does not justify automatically lowering the
original qualitative ratings.

## Verification

Run from the repository root with the project's Python environment and pytest installed.

```text
python -X utf8 -m pytest -q
```

`tests/test_risk_guardrails.py` covers the schema-valid wrong-output attack through
`POST /api/v1/recommendations`, a mixed supported/unsupported result, invalid
numeric scores, empty source data, unknown IDs, duplicates and empty evidence.
`tests/test_ch11_default_scorer.py` retains coverage for selected default routing,
explicit Ollama opt-in and fallback.

The guardrail tests cover synthetic fixtures. The benchmark in Part B supplies the
limited three-seeker quality baseline. Broader relevance, fairness, live feed
freshness and operational outage probabilities require further team evidence.

## Score support and consistent rankings (D4 and D6)

For scores at or above the display threshold, A4 requires a matching skill
and checks score <= round(70 * matched / required + 30). The 30 points
allow all experience, role and location bonuses. This shared
limit uses the offline rubric as a conservative upper bound for both
engines. It can exclude a high model score based on transferable skills.
It does not verify arbitrary text or calibrate scores. An empty requirement
list remains ineligible. Scores that pass are unchanged.

The employer workflow suppresses rankings if multiple scoring engines
contributed. A6 records the reason and the client requests a single-engine
retry. A complete switch to offline scoring remains available.
