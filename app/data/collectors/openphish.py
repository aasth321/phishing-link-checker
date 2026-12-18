
"""Collector for the OpenPhish community feed."""

import requests


FEED_URL = "https://openphish.com/feed.txt"

HEADERS = {
    "User-Agent": "PhishingLinkChecker/1.0 (educational research project)"
}


def collect_openphish_urls(limit: int = 20000) -> list[str]:
    """Download phishing URLs from the public OpenPhish feed."""

    response = requests.get(
        FEED_URL,
        headers=HEADERS,
        timeout=(10, 60),
    )
    response.raise_for_status()

    if not response.text.strip():
        raise RuntimeError("OpenPhish returned an empty feed.")

    collected = []

    for line in response.text.splitlines():
        url = line.strip()

        if not url or url.startswith("#"):
            continue

        collected.append(url)

        if limit > 0 and len(collected) >= limit:
            break

    return collected
