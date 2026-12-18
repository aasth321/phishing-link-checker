
"""Collector for the public PhishTank CSV feed."""

import csv
import io
from typing import Optional

import requests


BASE_URL = "https://data.phishtank.com/data/online-valid.csv"

HEADERS = {
    "User-Agent": "PhishingLinkChecker/1.0 (educational research project)"
}


def collect_phishtank_urls(
    app_key: Optional[str] = None,
    limit: int = 20000,
) -> list[str]:
    """
    Download verified, currently online phishing URLs from PhishTank.

    An application key is optional, but unauthenticated downloads
    may be rate-limited by PhishTank.
    """
    if app_key:
        feed_url = (
            "https://data.phishtank.com/data/"
            f"{app_key}/online-valid.csv"
        )
    else:
        feed_url = BASE_URL

    response = requests.get(
        feed_url,
        headers=HEADERS,
        timeout=(10, 60),
    )
    response.raise_for_status()

    if not response.text.strip():
        raise RuntimeError("PhishTank returned an empty response.")

    reader = csv.DictReader(io.StringIO(response.text))

    if not reader.fieldnames or "url" not in reader.fieldnames:
        raise RuntimeError(
            "Unexpected PhishTank response. CSV URL column not found."
        )

    collected = []

    for row in reader:
        url = (row.get("url") or "").strip()
        verified = (row.get("verified") or "").strip().lower()
        online = (row.get("online") or "").strip().lower()

        if not url:
            continue

        if verified != "yes" or online != "yes":
            continue

        collected.append(url)

        if limit > 0 and len(collected) >= limit:
            break

    return collected
