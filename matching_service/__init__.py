# Asset: AI Job Matching Platform. UC.1 steps 2, 3, 5, 7, 9. Orchestrates the walking skeleton.

from resume_profile import get_candidate_profile
from job_posting_source import get_job_listings
from llm_model_service import evaluate_matches

# Call resume_profile, job_posting_source, llm_model_service in order; return top result.
def get_ranked_recommendations(job_seeker_id: str) -> str:
    profile = get_candidate_profile(job_seeker_id)       # steps 3-4
    listings = get_job_listings()                        # steps 5-6
    matches = evaluate_matches(profile, listings)        # steps 7-8
    top = matches[0]
    return f"Top recommendation: {top['job_id']} (match {top['score']}%). Evidence: {top['evidence']}"