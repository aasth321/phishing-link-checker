
"""Collector for legitimate-domain candidates from Tranco."""

import csv
import io
import zipfile

import requests


TRANCO_URL = "https://tranco-list.eu/top-1m.csv.zip"

HEADERS = {
    "User-Agent": "PhishingLinkChecker/1.0 (educational research project)"
}


def collect_tranco_urls(limit: int = 20000) -> list[str]:
    """
    Download Tranco's latest standard list.

    Returns HTTPS homepage URLs for the selected top-ranked domains.
    These are provisional benign examples, not guaranteed-safe URLs.
    """

    response = requests.get(
        TRANCO_URL,
        headers=HEADERS,
        timeout=(10, 90),
    )
    response.raise_for_status()

    if not response.content:
        raise RuntimeError("Tranco returned an empty response.")

    try:
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            csv_files = [
                name for name in archive.namelist()
                if name.lower().endswith(".csv")
            ]

            if not csv_files:
                raise RuntimeError("No CSV file found inside Tranco ZIP.")

            with archive.open(csv_files[0]) as file:
                text_file = io.TextIOWrapper(
                    file,
                    encoding="utf-8",
                    errors="replace",
                    newline="",
                )

                reader = csv.reader(text_file)
                collected = []

                for row in reader:
                    if len(row) < 2:
                        continue

                    domain = row[1].strip().lower()

                    if not domain:
                        continue

                    collected.append(f"https://{domain}/")

                    if limit > 0 and len(collected) >= limit:
                        break

                return collected

    except zipfile.BadZipFile as exc:
        raise RuntimeError("Tranco download was not a valid ZIP file.") from exc
