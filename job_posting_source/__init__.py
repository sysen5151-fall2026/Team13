# Asset: Job Posting Source. UC.1 steps 5-6. Walking skeleton stub.

# Return hard-coded job listings.
def get_job_listings() -> list[dict]:
    return [
        {
            "job_id": "J001",
            "title": "Data Analyst",
            "company": "Acme Corp",
            "requirements": ["Python", "SQL"],
        },
        {
            "job_id": "J002",
            "title": "Software Engineer",
            "company": "Beta LLC",
            "requirements": ["Java", "Spring"],
        },
    ]