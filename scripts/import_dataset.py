
"""Import the processed URL dataset into SQLite."""

import csv
import sys

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import func

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.data.preprocessing import normalize_url
from app.database.connection import SessionLocal
from app.database.models import URLRecord


DATASET_PATH = (
    PROJECT_ROOT / "datasets" / "processed" / "urls.csv"
)


def parse_timestamp(value: str) -> datetime:
    """Parse an ISO timestamp or use the current UTC time."""

    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except (ValueError, AttributeError):
        return datetime.now(timezone.utc)


def import_dataset():
    """Import unique, valid URL records into the database."""

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    inserted = 0
    duplicates = 0
    invalid = 0

    required_columns = {
        "original_url",
        "normalized_url",
        "label",
        "source",
        "collected_at",
    }

    with DATASET_PATH.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("Dataset CSV has no header.")

        missing = required_columns - set(reader.fieldnames)

        if missing:
            raise ValueError(
                f"Dataset is missing columns: {missing}"
            )

        with SessionLocal() as db:

            # Load existing normalized URLs to make import idempotent.
            existing_urls = set(
                db.query(URLRecord.normalized_url).all()
            )

            existing_urls = {
                item[0] for item in existing_urls
            }

            pending_records = []

            for row in reader:

                original_url = (
                    row.get("original_url") or ""
                ).strip()

                normalized_url = normalize_url(
                    row.get("normalized_url") or ""
                )

                source = (row.get("source") or "").strip()

                try:
                    label = int(row.get("label"))
                except (ValueError, TypeError):
                    invalid += 1
                    continue

                if (
                    not original_url
                    or normalized_url is None
                    or not source
                    or label not in (0, 1)
                ):
                    invalid += 1
                    continue

                if normalized_url in existing_urls:
                    duplicates += 1
                    continue

                record = URLRecord(
                    original_url=original_url,
                    normalized_url=normalized_url,
                    source=source,
                    true_label=label,
                    created_at=parse_timestamp(
                        row.get("collected_at", "")
                    ),
                )

                pending_records.append(record)
                existing_urls.add(normalized_url)

            try:
                db.add_all(pending_records)
                db.commit()
                inserted = len(pending_records)

            except Exception:
                db.rollback()
                raise

            total_records = db.query(URLRecord).count()

            label_counts = (
                db.query(
                    URLRecord.true_label,
                    func.count(URLRecord.id),
                )
                .group_by(URLRecord.true_label)
                .all()
            )

    print("\n===== DATABASE IMPORT SUMMARY =====")
    print(f"New records inserted: {inserted}")
    print(f"Duplicates skipped: {duplicates}")
    print(f"Invalid records skipped: {invalid}")
    print(f"Total records in database: {total_records}")

    print("\nDatabase class distribution:")

    for label, count in label_counts:
        class_name = (
            "Phishing" if label == 1
            else "Legitimate candidate" if label == 0
            else "Unknown"
        )

        print(f"{class_name}: {count}")

    if total_records == 0:
        print("\nWARNING: Database contains no URL records.")
    else:
        print("\nDataset import completed successfully.")


if __name__ == "__main__":
    import_dataset()
