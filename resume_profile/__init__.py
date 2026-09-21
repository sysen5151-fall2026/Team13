# Asset: Resume / Profile. UC.1 steps 3-4. Walking skeleton stub.

# Return hard-coded candidate profile.
def get_candidate_profile(job_seeker_id: str) -> dict:
    return {
        "job_seeker_id": job_seeker_id,
        "skills": ["Python", "SQL", "Data Analysis"],
        "experience_years": 3,
        "preferences": {"location": "Remote", "role": "Data Analyst"},
    }