
"""Run all Day 1 data collectors and generate the dataset."""

import argparse
import csv
import json
import os
import sys

from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

# Make the project root importable when running this file directly.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

from app.data.collectors.phishtank import collect_phishtank_urls
from app.data.collectors.openphish import collect_openphish_urls
from app.data.collectors.legitimate import collect_tranco_urls
from app.data.dataset_builder import build_dataset


def load_local_csv(path: Path, limit: int) -> list[str]:
    """Load URLs from a local CSV containing a URL column."""

    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    urls = []

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("The CSV file has no header.")

        columns = {
            column.strip().lower(): column
            for column in reader.fieldnames
        }

        url_column = columns.get("url")

        if url_column is None:
            raise ValueError("The local CSV must contain a 'url' column.")

        for row in reader:
            url = (row.get(url_column) or "").strip()

            if url:
                urls.append(url)

            if limit > 0 and len(urls) >= limit:
                break

    return urls


def write_csv(path: Path, rows: list[dict]) -> None:
    """Save processed URL records to CSV."""

    path.parent.mkdir(parents=True, exist_ok=True)

    fields = [
        "original_url",
        "normalized_url",
        "label",
        "source",
        "collected_at",
    ]

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, data: dict) -> None:
    """Save collection statistics as formatted JSON."""

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Collect and prepare the phishing URL dataset."
    )

    parser.add_argument(
        "--max-per-source",
        type=int,
        default=20000,
        help="Maximum URLs collected from each phishing source.",
    )

    parser.add_argument(
        "--tranco-limit",
        type=int,
        default=20000,
        help="Maximum legitimate candidate domains from Tranco.",
    )

    parser.add_argument(
        "--phishing-csv",
        type=Path,
        help="Optional local phishing CSV fallback with a url column.",
    )

    parser.add_argument(
        "--legitimate-csv",
        type=Path,
        help="Optional local legitimate CSV fallback with a url column.",
    )

    args = parser.parse_args()

    if args.max_per_source < 0 or args.tranco_limit < 0:
        parser.error("Collection limits cannot be negative.")

    batches = []
    source_status = {}

    app_key = os.getenv("PHISHTANK_APP_KEY")

    print("\n===== PHISHING URL DATA COLLECTION =====\n")

    # 1. PhishTank
    try:
        print("Collecting from PhishTank...")

        urls = collect_phishtank_urls(
            app_key=app_key,
            limit=args.max_per_source,
        )

        if not urls:
            raise RuntimeError("No qualifying PhishTank URLs received.")

        batches.append(("phishtank", 1, urls))
        source_status["phishtank"] = f"SUCCESS: {len(urls)} URLs"

        print(f"PhishTank: {len(urls)} URLs collected.")

    except Exception as exc:
        source_status["phishtank"] = f"FAILED: {exc}"
        print(f"PhishTank unavailable: {exc}")

    # 2. OpenPhish
    try:
        print("\nCollecting from OpenPhish...")

        urls = collect_openphish_urls(
            limit=args.max_per_source
        )

        if not urls:
            raise RuntimeError("No OpenPhish URLs received.")

        batches.append(("openphish", 1, urls))
        source_status["openphish"] = f"SUCCESS: {len(urls)} URLs"

        print(f"OpenPhish: {len(urls)} URLs collected.")

    except Exception as exc:
        source_status["openphish"] = f"FAILED: {exc}"
        print(f"OpenPhish unavailable: {exc}")

    # 3. Tranco
    try:
        print("\nCollecting legitimate candidates from Tranco...")

        urls = collect_tranco_urls(
            limit=args.tranco_limit
        )

        if not urls:
            raise RuntimeError("No Tranco domains received.")

        batches.append(("tranco_top_sites_proxy", 0, urls))
        source_status["tranco"] = f"SUCCESS: {len(urls)} domains"

        print(f"Tranco: {len(urls)} domains collected.")

    except Exception as exc:
        source_status["tranco"] = f"FAILED: {exc}"
        print(f"Tranco unavailable: {exc}")

    # 4. Optional local CSV fallbacks
    fallback_options = [
        (args.phishing_csv, "local_phishing_csv", 1),
        (args.legitimate_csv, "local_legitimate_csv", 0),
    ]

    for path, source, label in fallback_options:
        if path is None:
            continue

        try:
            urls = load_local_csv(path, limit=0)

            if urls:
                batches.append((source, label, urls))
                source_status[source] = f"SUCCESS: {len(urls)} URLs"
            else:
                source_status[source] = "FAILED: No URLs found"

        except Exception as exc:
            source_status[source] = f"FAILED: {exc}"
            print(f"{source} unavailable: {exc}")

    # 5. Build and validate the combined dataset
    print("\n===== BUILDING DATASET =====")

    rows, stats = build_dataset(batches)

    class_counts = Counter(row["label"] for row in rows)

    phishing_count = class_counts.get(1, 0)
    legitimate_count = class_counts.get(0, 0)

    if phishing_count == 0 or legitimate_count == 0:
        print("\nERROR: Both classes are required.")
        print("A valid dataset was not generated.")
        print("Check the failed sources or provide local CSV files.")
        return 1

    # 6. Save final outputs
    dataset_path = (
        PROJECT_ROOT / "datasets" / "processed" / "urls.csv"
    )

    report_path = (
        PROJECT_ROOT / "reports" / "data_collection_summary.json"
    )

    write_csv(dataset_path, rows)

    summary = {
        "project": "Phishing Link Checker",
        "stage": "Day 1 - Data Collection",
        "label_convention": {
            "1": "Phishing",
            "0": "Legitimate candidate",
        },
        "source_status": source_status,
        "collection_statistics": stats,
        "class_counts": {
            "phishing": phishing_count,
            "legitimate_candidates": legitimate_count,
        },
        "total_unique_urls": len(rows),
        "dataset_file": str(dataset_path.relative_to(PROJECT_ROOT)),
        "data_quality_note": (
            "Tranco popularity rankings are weak benign labels. "
            "They do not guarantee that every listed URL or page "
            "is harmless. Labels retain their source for auditing."
        ),
    }

    write_json(report_path, summary)

    print("\n===== COLLECTION SUMMARY =====")
    print(f"Phishing URLs: {phishing_count}")
    print(f"Legitimate candidates: {legitimate_count}")
    print(f"Invalid records removed: {stats['invalid_records']}")
    print(f"Duplicates removed: {stats['duplicate_records']}")
    print(f"Label conflicts: {stats['label_conflicts']}")
    print(f"Unique URLs saved: {len(rows)}")

    print(f"\nDataset saved to: {dataset_path}")
    print(f"Report saved to: {report_path}")

    print("\nData collection completed successfully.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
