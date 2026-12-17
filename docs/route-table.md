# TalentMatch entry points

The root page links to three workspaces. All JSON routes below use /api/v1. The full schema is in contracts/api-v1.yaml and the dispatcher is in job_seeker_interface/server.py.

| Page | Use case | Request | Result |
|---|---|---|---|
| /seeker | UC.1 | GET job-seekers, GET profiles/{id}, GET jobs, POST recommendations | Ranked job cards |
| /seeker | UC.2 | Expand match details or compare selected cards in the browser | Skill and experience evidence |
| /profile | UC.3 | POST profiles, POST profiles/{id}, POST profiles/{id}/reset | Local profile changes or restored seed |
| /employer | UC.4 | GET jobs, POST candidate-recommendations with job_id | Ranked candidates |
| /employer | UC.5 | Inspect or compare candidate cards in the browser | Candidate evidence |
| /employer | UC.6 | POST candidate-recommendations with custom_job in place of job_id | Ranking for temporary criteria |

The CLI supports UC.1 with `python3 app.py --cli JS-001`. The A3 operations use POST matching-requests/validate, /assemble and /construct. A6 supports GET matching-requests/{request_id}/status and POST matching-requests/{request_id}/recovery. History is process-local.
