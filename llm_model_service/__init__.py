# Asset: LLM / AI Model Service. UC.1 steps 7-8. Walking skeleton stub.

# Return hard-coded match scores and evidence.
def evaluate_matches(candidate_profile: dict, job_listings: list[dict]) -> list[dict]:
    return [
        {
            "job_id": "J001",
            "score": 92,
            "evidence": "Python and SQL match job requirements.",
        },
        {
            "job_id": "J002",
            "score": 35,
            "evidence": "Candidate lacks Java and Spring experience.",
        },
    ]