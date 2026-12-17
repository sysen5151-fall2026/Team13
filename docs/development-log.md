# Team 13 | Implementation provenance and review decisions

AI Job Matching Platform · SYSEN 5151 · Nuo Chen  
Reference implementation `8db0754` · Candidate replay on 16 December 2026

## Scope and attribution

The repository entries below preserve the original contributor names. The later product review uses two exchanges from Nuo Chen’s development transcript with ChatGPT. The transcript contained extra terminal output and personal file paths. Only the relevant prompts and technical observations are reproduced here. Source line numbers refer to the original transcript export supplied by Chen.

## Chapter sequence

| Chapters | Contributor or record | Decision and supporting evidence |
|---|---|---|
| 1 | Yixun Zhou, 20 September, marked “No Assistant” | The scaffold defined participant directories. The framework suggestion was excluded. This entry is outside the count of assistant generations. See `prompts/2026-09-20-ch1-scaffold.md`. |
| 2 | `prompts/2026-09-20-walking-skeleton.md` | A fixed response exercised the ten-call UC.1 path. The brief establishes intended scope only. |
| 3–7 | Stakeholder needs, allocation and interface records | N.8 and N.10 connect request completion and limited disclosure to A3.1–5. Design records identify the inputs to generation. |
| 8–9 | Antong Dai, 9 November, Claude (Anthropic) | The five A3 modules implement request preparation. The component prompt and implementation checks follow below. |
| 10 | UC.1 simulation and timing records | Stage timings distinguish request preparation from scorer time. |
| 11 | ADR-0003, PR #2 | The product defaults to deterministic scoring. Ollama remains an explicit option. |
| 12 | R1 register, RM.1 and commit e79c8ff | The support check precedes ranking. The failure tests distinguish unsupported and partially supported scores. |

The scaffold entry does not identify an independent reviewer. Chapters 2–7 and 10–12 have no linked generation-level review history in that log. The later sessions below document product review separately. They are not backdated to earlier chapters.

## A3 | Request preparation

Reviewed by: Antong Dai and Haoran Li  
Reviewer attribution supplied by Nuo Chen. Antong Dai also contributed to the A3 implementation.

Original brief from `prompts/2026-11-09-a3-prepare-matching-requests.md`, preserved in the repository.

> # Prompt - A3 Prepare Matching Requests (Chapters 8-9 product build)
> 
> Context: AI Job Matching Platform. Implement the selected function A3 Prepare Matching Requests and its second-level decomposition, and a demo web interface for UC.1.
> Component: 1.1.3 Matching Request Subsystem (matching_service/prepare_matching_requests/), components 1.1.3.1-1.1.3.5; supporting first-level functions A1, A2, A4, A5, A6; job_seeker_interface/ web page.
> Function performed: A3 and A3.1 Receive Recommendation Requests, A3.2 Assemble Matching Information, A3.3 Construct Structured Matching Requests, A3.4 Report Matching Request Status, A3.5 Apply Recovery Instructions.
> Requirements: system 1.4.3; component MRS.1.1.1-1.1.4, MRS.1.2.1-1.2.2, MRS.1.3.5, MRS.1.4.1-1.4.5, MRS.2.1.1-2.1.3.
> Interfaces: IDEF0 ICOMs of A3 - inputs 1 Recommendation Request, 2 Candidate and Job Information, 4 Current Job Listings; control Recovery Instructions; outputs 5 Structured Matching Request, Matching Request Status; internal flows 1.1, 4.1, Recovery Execution Control.
> Constraints: Python 3.12; standard library only; local model per ADR-0001 with an offline fallback; one module per function, function ID in each docstring, signatures built from ICOMs.
> Success criteria: UC.1 runs end to end in the browser and on the command line; every A3 requirement has a test named by its ID; CI passes; traceability.md, route-table.md and api-v1.yaml match the code.
> Output format: Python modules, tests, docs, contract, CI workflow.
> Out of scope: UC.2-UC.6, persistent storage, authentication, hosted model APIs.

### Assumptions and dispositions

| Assumption in the A3 record | Product disposition |
|---|---|
| Standard-library server | The local server uses Python HTTP classes. ADR-0002 documents the decision. |
| Offline fallback | The fallback remains available when local inference fails. The trade study subsequently selected offline scoring as the default. |
| Eight jobs per call and five on recovery | Normal operation partitions the eligible catalog. A bounded recovery action handles oversize requests separately. The two numbers are implementation assumptions in the source log. |
| A3.4 status naming | The package implements `report_matching_request_status`. |
| Synthetic data | The expanded demonstration uses a catalog of 30 profiles and 40 jobs. |

The functional requirement replay passed all 16 tests. MRS.1.4.3 checks the request schema. MRS.1.4.5 rejects an instruction for a different request ID. MRS.2.1.3 limits the outgoing candidate fields to skills, experience and preferences. These are automated checks.

## Example 1 | Role and location filters

Nuo Chen · ChatGPT · Phase 4.8.1 · transcript lines 1280–1300 and 1456–1488

> 我觉得这个是好的 但是我希望保留如图 而不是broader strict  其他没毛病 开始吧

English translation: “I like this, but I want to keep what’s in the screenshot instead of ‘Broader / Strict.’ Everything else looks fine. Go ahead.”

The proposed compact controls treated the two modes as self-explanatory. Chen rejected that shorthand while retaining the rest of the redesign. The final form pairs “Explore broader opportunities” with “Only show preferred roles” and provides separate location controls. The wording distinguishes ranking preferences from exclusion rules. The source is `job_seeker_interface/static/index.html`. The 14 tests in `tests/test_search_preferences.py` check filter behavior. They do not measure comprehension.

## Example 2 | Verification after UI changes

Nuo Chen · ChatGPT · Phase 5 · transcript lines 1754–1760, 2517–2735, 3956–4275 and 5316–5629

> 好了 下一面呢 我需要做什么 test我的demo ？

English translation: “Okay, what’s next? What do I need to do to test my demo?”

The test request left the observation point implicit. Generated fixtures and assertions used plausible field names that differed from the interface. Chen ran the checks, returned diagnostic output and used the actual serialized data to resolve the discrepancies.

| Test file under tests/ | Original failure | Correction and current replay |
|---|---|---|
| test_batch_matching.py | 1 failure and 10 passes. The ordering assertion attempted to read `score`. | A5 maps the internal `score` to `match_score`. The corrected test checks five values in descending order, each between 40 and 100. 11 passed. |
| test_recommendation_insights.py | 7 failures and 8 passes. Individual outcomes had no `status` field. | The assertions use `state` and `match_score` for the public job outcomes. 15 passed. |
| test_custom_hiring.py | 7 failures and 19 passes. Valid requests returned HTTP 400. | The fixture now sends `requirements` and `min_experience_years`. The transcript records 26 passes after correction. The new replay also passed all 26. |

The custom-hiring example explains why the entire suite was rerun. A malformed fixture can make a negative test pass before it reaches the condition under test. Checking a valid example against the API contract first prevents that false positive.

## Counting rule

The two exchanges above document four distinct product decisions: one rejected wording proposal and three revised test suites. They document zero rejections of a complete generation and zero formal promotions of an assumption to a requirement. The seven failures in one suite represent seven failing tests, not seven rejected generations. No semester-wide denominator is inferred.

The five replay groups accounted for 82 passes in the earlier 229-test suite. ChatGPT assisted with the later reproducibility tooling, test replay and report editing. Claude and ChatGPT are development assistants. The optional runtime model is Llama 3.2 3B through Ollama.

## Subsequent integration checks

The D4 regression injects a 98-point result for J016 when the profile meets one of three required skills. The support limit is 53, so the result is excluded before ranking. Five boundary cases cover one, two and three matching skills. The D6 regression simulates a scorer change during recruitment and checks the empty ranking, warning and A6 event. These seven cases expand the suite from 229 to 236. ChatGPT assisted with the implementation and test cases. The controlled inputs isolate these behaviors from live model variability.

## PR #3 and follow-up verification

[cicidai07 reviewed 8db0754](https://github.com/sysen5151-fall2026/Team13/pull/3) against 1.4.3–1.4.5, MRS.1.3.5, MRS.1.4.3 and MRS.2.1.3. The reviewer reported 229 offline passes. Six subsequent cases in test_model_response_validation cover a valid boundary pair, duplicate and missing jobs, an excessive score, empty evidence and a Boolean score. These bring the local suite to 242 cases. Generated profile overrides are excluded by .gitignore. The two existing error contracts remain distinct for client compatibility.
