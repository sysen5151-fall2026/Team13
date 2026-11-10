# Prompt - A3 Prepare Matching Requests (Chapters 8-9 product build)

Context: AI Job Matching Platform. Implement the selected function A3 Prepare Matching Requests and its second-level decomposition, and a demo web interface for UC.1.
Component: 1.1.3 Matching Request Subsystem (matching_service/prepare_matching_requests/), components 1.1.3.1-1.1.3.5; supporting first-level functions A1, A2, A4, A5, A6; job_seeker_interface/ web page.
Function performed: A3 and A3.1 Receive Recommendation Requests, A3.2 Assemble Matching Information, A3.3 Construct Structured Matching Requests, A3.4 Report Matching Request Status, A3.5 Apply Recovery Instructions.
Requirements: system 1.4.3; component MRS.1.1.1-1.1.4, MRS.1.2.1-1.2.2, MRS.1.3.5, MRS.1.4.1-1.4.5, MRS.2.1.1-2.1.3.
Interfaces: IDEF0 ICOMs of A3 - inputs 1 Recommendation Request, 2 Candidate and Job Information, 4 Current Job Listings; control Recovery Instructions; outputs 5 Structured Matching Request, Matching Request Status; internal flows 1.1, 4.1, Recovery Execution Control.
Constraints: Python 3.12; standard library only; local model per ADR-0001 with an offline fallback; one module per function, function ID in each docstring, signatures built from ICOMs.
Success criteria: UC.1 runs end to end in the browser and on the command line; every A3 requirement has a test named by its ID; CI passes; traceability.md, route-table.md and api-v1.yaml match the code.
Output format: Python modules, tests, docs, contract, CI workflow.
Out of scope: UC.2-UC.6, persistent storage, authentication, hosted model APIs.
