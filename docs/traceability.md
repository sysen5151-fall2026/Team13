# Traceability: Model → Code → Requirement → Test

Function IDs, requirement IDs and asset names are the Innoslate model names (Team 13).
Selected function for the Chapter 8–9 decomposition and the product demo: **A3 Prepare Matching Requests**
(asset 1.1.3 Matching Request Subsystem). Tests are in `tests/test_functional_requirements.py`
and run in CI (`.github/workflows/tests.yml`).

## A3 Prepare Matching Requests and its second-level functions

| Function ID | Function | Asset (mechanism) | Module path | Requirement ID | Test name |
|---|---|---|---|---|---|
| A3 | Prepare Matching Requests | 1.1.3 Matching Request Subsystem | `matching_service/prepare_matching_requests/__init__.py` | 1.4.3 | `test_1_4_3_platform_prepares_matching_requests` |
| A3 | Prepare Matching Requests | 1.1.3 Matching Request Subsystem | `matching_service/prepare_matching_requests/__init__.py` | MRS.2.1.1 | `test_MRS_2_1_1_prepares_at_least_99_percent_of_valid_requests` |
| A3.1 | Receive Recommendation Requests | 1.1.3.1 Request Intake Component | `matching_service/prepare_matching_requests/a3_1_receive_recommendation_requests.py` | MRS.1.1.1 | `test_MRS_1_1_1_accepts_recommendation_request` |
| A3.1 | Receive Recommendation Requests | 1.1.3.1 Request Intake Component | `matching_service/prepare_matching_requests/a3_1_receive_recommendation_requests.py` | MRS.1.4.1 | `test_MRS_1_4_1_validates_request_before_assembly` |
| A3.2 | Assemble Matching Information | 1.1.3.2 Matching Data Assembly Component | `matching_service/prepare_matching_requests/a3_2_assemble_matching_information.py` | MRS.1.1.2 | `test_MRS_1_1_2_accepts_candidate_and_job_information` |
| A3.2 | Assemble Matching Information | 1.1.3.2 Matching Data Assembly Component | `matching_service/prepare_matching_requests/a3_2_assemble_matching_information.py` | MRS.1.1.3 | `test_MRS_1_1_3_accepts_current_job_listings` |
| A3.2 | Assemble Matching Information | 1.1.3.2 Matching Data Assembly Component | `matching_service/prepare_matching_requests/a3_2_assemble_matching_information.py` | MRS.1.4.2 | `test_MRS_1_4_2_assembles_only_authorized_information` |
| A3.2 | Assemble Matching Information | 1.1.3.2 Matching Data Assembly Component | `matching_service/prepare_matching_requests/a3_2_assemble_matching_information.py` | MRS.2.1.3 | `test_MRS_2_1_3_excludes_personal_data_from_ai_request` |
| A3.3 | Construct Structured Matching Requests | 1.1.3.3 Request Construction Component | `matching_service/prepare_matching_requests/a3_3_construct_structured_matching_requests.py` | MRS.1.2.1 | `test_MRS_1_2_1_provides_structured_matching_request` |
| A3.3 | Construct Structured Matching Requests | 1.1.3.3 Request Construction Component | `matching_service/prepare_matching_requests/a3_3_construct_structured_matching_requests.py` | MRS.1.4.3 | `test_MRS_1_4_3_constructs_request_in_agreed_structure` |
| A3.3 | Construct Structured Matching Requests | 1.1.3.3 Request Construction Component | `matching_service/prepare_matching_requests/a3_3_construct_structured_matching_requests.py` | MRS.1.3.5 | `test_MRS_1_3_5_interfaces_with_ai_service` |
| A3.4 | Report Matching Request Status | 1.1.3.4 Status Reporting Component | `matching_service/prepare_matching_requests/a3_4_report_matching_request_status.py` | MRS.1.2.2 | `test_MRS_1_2_2_provides_status_to_operations_monitoring` |
| A3.4 | Report Matching Request Status | 1.1.3.4 Status Reporting Component | `matching_service/prepare_matching_requests/a3_4_report_matching_request_status.py` | MRS.1.4.4 | `test_MRS_1_4_4_reports_request_identity_stage_and_state` |
| A3.4 | Report Matching Request Status | 1.1.3.4 Status Reporting Component | `matching_service/prepare_matching_requests/a3_4_report_matching_request_status.py` | MRS.2.1.2 | `test_MRS_2_1_2_failure_status_includes_category` |
| A3.5 | Apply Recovery Instructions | 1.1.3.5 Recovery Control Component | `matching_service/prepare_matching_requests/a3_5_apply_recovery_instructions.py` | MRS.1.1.4 | `test_MRS_1_1_4_accepts_recovery_instructions` |
| A3.5 | Apply Recovery Instructions | 1.1.3.5 Recovery Control Component | `matching_service/prepare_matching_requests/a3_5_apply_recovery_instructions.py` | MRS.1.4.5 | `test_MRS_1_4_5_applies_recovery_only_to_identified_request` |

## Other first-level functions in UC.1

The [product trace](implementation_trace.csv) distinguishes executable checks from system acceptance cases.

| Function ID | Function | Asset (mechanism) | Module path | Requirement ID | Test name |
|---|---|---|---|---|---|
| A0 | Provide Explainable Job and Candidate Recommendations | 1.1 AI Job Matching Platform | `matching_service/__init__.py` | — | — |
| A1 | Manage Candidate and Job Information | 1.1.1 Profile Data Subsystem | `matching_service/a1_manage_candidate_and_job_information.py` | 1.4.1 | — |
| A2 | Retrieve Job Listings | 1.1.2 Job Listing Integration Subsystem | `matching_service/a2_retrieve_job_listings.py` | 1.4.2 | — |
| A4 | Process and Rank Matching Results | 1.1.4 Ranking Engine Subsystem | `matching_service/a4_process_and_rank_matching_results.py` | 1.4.4 | — |
| A5 | Present Recommendations and Explanations | 1.1.5 Recommendation Presentation Subsystem | `matching_service/a5_present_recommendations_and_explanations.py` | 1.4.5 | — |
| A6 | Monitor and Support Platform Operations | 1.1.6 Operations Monitoring Subsystem | `matching_service/a6_monitor_and_support_platform_operations.py` | 1.4.6 | — |

## ICOM → code type (A3)

| IDEF0 arrow | Kind | Type in `flows.py` | Produced by → used by |
|---|---|---|---|
| 1 Recommendation Request | Input | `RecommendationRequest` | Job Seeker → A3.1 |
| 2 Candidate and Job Information | Input | `CandidateAndJobInformation` | A1 → A3.2 |
| 4 Current Job Listings | Input | `CurrentJobListings` | A2 → A3.2 |
| Recovery Instructions | Control | `RecoveryInstructions` | A6 → A3.5 |
| 1.1 Validated Recommendation Request | Internal | `ValidatedRecommendationRequest` | A3.1 → A3.2 |
| 4.1 Assembled Matching Information | Internal | `AssembledMatchingInformation` | A3.2 → A3.3 |
| Recovery Execution Control | Internal control | `RecoveryExecutionControl` | A3.5 → A3.3 |
| Matching Request Status | Internal / Output | `MatchingRequestStatus` | A3.3 → A3.4 → A6 |
| 5 Structured Matching Request | Output | `StructuredMatchingRequest` | A3.3 → LLM / AI Model Service |
