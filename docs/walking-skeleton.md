# UC.1 - Job Seeker Obtains Ranked Job Recommendations

This file transcribes the UC.1 sequence diagram into a numbered call list.
Each participant is named with its asset name from the Innoslate model.

1. Job Seeker -> job_seeker_interface: submits recommendation_request
2. job_seeker_interface -> matching_service: get_ranked_recommendations(job_seeker_id)
3. matching_service -> resume_profile: get_candidate_profile(job_seeker_id)
4. resume_profile -> matching_service: returns candidate_profile
5. matching_service -> job_posting_source: get_job_listings()
6. job_posting_source -> matching_service: returns job_listings
7. matching_service -> llm_model_service: evaluate_matches(candidate_profile, job_listings)
8. llm_model_service -> matching_service: returns match_scores_and_evidence
9. matching_service -> job_seeker_interface: returns ranked_recommendations
10. job_seeker_interface -> Job Seeker: displays ranked_recommendations