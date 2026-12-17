
# Asset: X.3 Job Posting Source (external system). UC.1 steps 5-6.
# Stand-in for the external feed: returns current listings as JSON-shaped dicts.
# Supports baseline, recovery-test, and expanded demonstration datasets.

from __future__ import annotations

import json
import os
from copy import deepcopy
from pathlib import Path

_DATA_DIR = Path(__file__).parent

_FEED = json.loads(
    (_DATA_DIR / "listings.json").read_text(encoding="utf-8")
)

_EXPANDED_FILE = _DATA_DIR / "listings_expanded.json"


def get_job_listings(feed: str = "standard") -> list[dict]:
    """Return current synthetic job listings.

    standard: Original seven listings.
    extended: Original fourteen listings for A3 recovery tests.
    expanded: Forty listings for full product demonstration.
    """

    dataset = os.environ.get(
        "MATCHING_DATASET", "standard"
    ).strip().lower()

    if dataset not in ("standard", "expanded"):
        raise ValueError(
            "MATCHING_DATASET must be standard or expanded"
        )

    # The expanded product uses the full dataset by default.
    # Explicit extended-feed recovery tests remain unchanged.
    if feed == "standard" and dataset == "expanded":
        feed = "expanded"

    if feed not in ("standard", "extended", "expanded"):
        raise ValueError(f"Unknown job listing feed: {feed}")

    listings = list(_FEED["standard"])

    if feed in ("extended", "expanded"):
        listings += _FEED["extended_additions"]

    if feed == "expanded":
        additional = json.loads(
            _EXPANDED_FILE.read_text(encoding="utf-8")
        )

        listings += additional

    # Prevent accidental duplicate identifiers.
    ids = [job["job_id"] for job in listings]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate job IDs detected")

    return deepcopy(listings)
