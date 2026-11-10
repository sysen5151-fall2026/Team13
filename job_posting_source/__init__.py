# Asset: X.3 Job Posting Source (external system). UC.1 steps 5-6.
# Stand-in for the external feed: returns current listings as JSON-shaped dicts.

from __future__ import annotations

import json
from pathlib import Path

_FEED = json.loads((Path(__file__).parent / "listings.json").read_text())


def get_job_listings(feed: str = "standard") -> list[dict]:
    """Return current job listings.

    feed="standard" returns the normal feed. feed="extended" adds more listings, which
    exceeds the agreed AI request size and is used to demonstrate A3 recovery.
    """
    listings = list(_FEED["standard"])
    if feed == "extended":
        listings += _FEED["extended_additions"]
    return [dict(job) for job in listings]
