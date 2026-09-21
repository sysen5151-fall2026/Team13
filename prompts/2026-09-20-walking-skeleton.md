# Prompt - Chapter 2 Walking Skeleton

Context: AI Job Matching Platform. Chapter 2 walking skeleton for UC.1 Job Seeker Obtains Ranked Job Recommendations.
Component: job_seeker_interface/, matching_service/, resume_profile/, job_posting_source/, llm_model_service/
Function performed: UC.1 sequence diagram, 10 calls (see docs/walking-skeleton.md)
Requirements: none exist yet - traces to UC.1, not a requirement ID
Interfaces: the 10 calls listed in docs/walking-skeleton.md, with message name and participant for each
Constraints: Python 3.12; every stub returns a hard-coded value of the correct shape; no real data access, no real model call, no error handling, no retries, no logging
Success criteria: one user action (job seeker ID in) returns one stubbed response (recommendation string out) through all participants
Output format: one function per participant, matching the call list's message names, plus the orchestration call in matching_service/
Out of scope: real data access, real LLM call, error handling, retries, logging, any participant not named in the call list