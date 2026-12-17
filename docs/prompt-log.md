# Prompt Log

This file records significant AI-assisted generations that produced code kept in the product. Each entry names the model entities and requirement IDs the prompt was built from, the reviewer, and the disposition of any assistant assumptions.

## 2026-09-20 - Yixun Zhou - [No Assistant]

Built from: docs/context.md (Job Seeker, Employer/Recruiter, Job Posting Source, LLM/AI Model Service); no requirements exist yet - this is the Chapter 1 scaffold
Prompt: prompts/2026-09-20-ch1-scaffold.md
Reviewed by: No reviewer identified in the scaffold entry - accepted directory names and dependency list; rejected any working endpoint added under out-of-scope
Assistant assumptions: assumed a web framework; not requested at this stage - removed, noted as candidate requirement for later
## 2026-11-09 - Antong Dai - Claude (Anthropic)

Built from: A3 Prepare Matching Requests and A3.1-A3.5 (second-level IDEF0); assets 1.1.3 and 1.1.3.1-1.1.3.5; requirements 1.4.3, MRS.1.1.1-1.1.4, MRS.1.2.1-1.2.2, MRS.1.3.5, MRS.1.4.1-1.4.5, MRS.2.1.1-2.1.3; UC.1 trace numbering (flows 1-7, 1.1, 4.1, 6.1)
Prompt: prompts/2026-11-09-a3-prepare-matching-requests.md
Reviewed by: Antong Dai and Haoran Li (reviewer attribution supplied by Nuo Chen)
Assistant assumptions: (1) standard-library web server instead of a framework - recorded as ADR-0002 (Proposed); (2) offline scorer used when Ollama is unavailable - recorded in ADR-0002; (3) agreed AI request limit of 8 jobs and a recovery procedure that rebuilds with the 5 most relevant jobs - values are assumptions to be confirmed against MRS.1.4.3 and 1.4.6.3; (4) A3.4 named "Report Matching Request Status" to match the function hierarchy; (5) sample profiles and listings are invented demo data
