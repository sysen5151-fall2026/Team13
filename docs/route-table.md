# Route Table (Lab Manual Ch 6)

Product entry points mapped to the use cases they serve. Start the product with `python app.py`
(web, http://127.0.0.1:8000) or `python app.py --cli JS-001` (terminal).

| Entry point | Method / command | Use case | Actor | First flow in | Last flow out | Handler |
|---|---|---|---|---|---|---|
| `/` | GET (browser) | UC.1 Job Seeker Obtains Ranked Job Recommendations | Job Seeker | — (page load) | — | `job_seeker_interface/static/index.html` |
| `/api/v1/recommendations` | POST | UC.1 Job Seeker Obtains Ranked Job Recommendations | Job Seeker | 1 Recommendation Request | 7 Ranked Job Recommendations and Explanations | `matching_service.get_ranked_recommendations` |
| `python app.py --cli <job_seeker_id>` | command line | UC.1 Job Seeker Obtains Ranked Job Recommendations | Job Seeker | 1 Recommendation Request | 7 Ranked Job Recommendations and Explanations | `job_seeker_interface.request_recommendations` |
| `/api/v1/job-seekers` | GET | UC.1 (support: choose the requesting job seeker) | Job Seeker | — | — | `resume_profile.list_job_seekers` |

Internal-flow operations of A3 (not user entry points) are listed in `contracts/api-v1.yaml`.

Not yet implemented: UC.2–UC.6 (Employer / Recruiter and profile-maintenance use cases).
