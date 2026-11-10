"""A2 Retrieve Job Listings.

Function ID: A2
Mechanism:   1.1.2 Job Listing Integration Subsystem
Inputs:      Job Listings and Position Requirements (Job Posting Source)
Outputs:     [3] Job Listing Request -> Job Posting Source
             [4] Current Job Listings -> A3
Requirements: system 1.4.2
"""

from __future__ import annotations

import job_posting_source


def retrieve_job_listings(feed: str = "standard") -> list[dict]:
    """Send the job listing request [3] and return the current listings [4]."""
    job_listing_request = {"feed": feed}                       # [3]
    return job_posting_source.get_job_listings(**job_listing_request)
