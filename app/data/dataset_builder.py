
"""Combine, validate, label and deduplicate collected URL records."""

from datetime import datetime, timezone
from typing import Iterable

from app.data.preprocessing import normalize_url


def build_dataset(
    batches: Iterable[tuple[str, int, list[str]]],
) -> tuple[list[dict], dict]:
    """
    Build a unified dataset.

    Label convention:
        1 = Phishing
        0 = Legitimate candidate

    If a URL appears with conflicting labels, phishing takes priority.
    """

    records_by_url = {}

    stats = {
        "received_records": 0,
        "invalid_records": 0,
        "duplicate_records": 0,
        "label_conflicts": 0,
        "source_counts": {},
    }

    for source, label, urls in batches:
        stats["source_counts"][source] = {
            "received": len(urls),
            "valid": 0,
        }

        for raw_url in urls:
            stats["received_records"] += 1

            original_url = raw_url.strip() if isinstance(raw_url, str) else ""
            normalized_url = normalize_url(original_url)

            if normalized_url is None:
                stats["invalid_records"] += 1
                continue

            stats["source_counts"][source]["valid"] += 1

            record = {
                "original_url": original_url,
                "normalized_url": normalized_url,
                "label": label,
                "source": source,
                "collected_at": datetime.now(
                    timezone.utc
                ).isoformat(),
            }

            existing = records_by_url.get(normalized_url)

            if existing is None:
                records_by_url[normalized_url] = record

            else:
                stats["duplicate_records"] += 1

                if existing["label"] != label:
                    stats["label_conflicts"] += 1

                    # A verified phishing observation takes priority
                    # over a domain-ranking-based benign label.
                    if label == 1:
                        records_by_url[normalized_url] = record

    return list(records_by_url.values()), stats
