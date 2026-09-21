# Asset: Job Seeker. UC.1 steps 1 and 10. Front end stub.

from matching_service import get_ranked_recommendations

# Send request to matching_service.
def request_recommendations(job_seeker_id: str) -> str:
    return get_ranked_recommendations(job_seeker_id)

# Print result for the Job Seeker.
def display_recommendations(message: str) -> None:
    print(message)