# Asset: X.1 Job Seeker interface. UC.1 steps 1 and 10.
# Web page: job_seeker_interface/server.py + static/index.html. CLI helpers below.

from __future__ import annotations

from matching_service import get_ranked_recommendations


def request_recommendations(job_seeker_id: str, max_results: int = 3, listing_feed: str = "standard") -> dict:
    """Step 1: submit [1] Recommendation Request; returns the UC.1 result."""
    return get_ranked_recommendations(
        {"job_seeker_id": job_seeker_id, "max_results": max_results}, listing_feed=listing_feed
    )


def display_recommendations(result: dict) -> None:
    """Step 10: show [7] Ranked Job Recommendations and Explanations."""
    if result.get("error"):
        err = result["error"]
        print(f"No recommendations: {err['stage']} failed ({err.get('failure_category')}): {err.get('detail', '')}")
        return
    print(f"Request {result['request_id']}  (scored by {result['model']})")
    for rec in result["recommendations"]:
        print(f"  {rec['rank']}. {rec['title']} - {rec['company']}, {rec['location']}  [{rec['match_score']}%]")
        print(f"     {rec['explanation']}")
