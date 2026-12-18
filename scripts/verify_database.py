
"""Verify the contents and integrity of the project SQLite database."""

from pathlib import Path

from sqlalchemy import func, inspect, text

from app.database.connection import engine, SessionLocal
from app.database.models import (
    URLRecord,
    Verdict,
    URLListEntry,
    Report,
    ModelVersion,
)


def verify_database():
    print("\n========== DATABASE VERIFICATION ==========\n")

    # 1. Confirm the database location.
    database_path = engine.url.database

    print("DATABASE LOCATION:")
    print(database_path)

    if database_path:
        print("Database file exists:", Path(database_path).exists())

    # 2. Confirm all required tables.
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    required = {
        "urls",
        "verdicts",
        "lists",
        "reports",
        "model_versions",
    }

    print("\nTABLE VERIFICATION:")

    for table in sorted(required):
        status = "FOUND" if table in tables else "MISSING"
        print(f"{table}: {status}")

    if required - tables:
        raise RuntimeError("One or more required tables are missing.")

    with SessionLocal() as db:

        # 3. Count the records in each table.
        print("\nRECORD COUNTS:")

        counts = {
            "URLs": db.query(URLRecord).count(),
            "Verdicts": db.query(Verdict).count(),
            "Lists": db.query(URLListEntry).count(),
            "Reports": db.query(Report).count(),
            "Model Versions": db.query(ModelVersion).count(),
        }

        for name, count in counts.items():
            print(f"{name}: {count}")

        # 4. Check URL label distribution.
        print("\nURL CLASS DISTRIBUTION:")

        labels = (
            db.query(
                URLRecord.true_label,
                func.count(URLRecord.id),
            )
            .group_by(URLRecord.true_label)
            .all()
        )

        for label, count in labels:
            name = {
                1: "Phishing",
                0: "Legitimate candidates",
                None: "Unknown ground truth",
            }.get(label, "Other")

            print(f"{name}: {count}")

        # 5. Check URL source distribution.
        print("\nURL SOURCE DISTRIBUTION:")

        sources = (
            db.query(
                URLRecord.source,
                func.count(URLRecord.id),
            )
            .group_by(URLRecord.source)
            .all()
        )

        for source, count in sources:
            print(f"{source}: {count}")

        # 6. Display a few collected URLs.
        print("\nSAMPLE COLLECTED URL RECORDS:")

        samples = (
            db.query(URLRecord)
            .order_by(URLRecord.id)
            .limit(5)
            .all()
        )

        for record in samples:
            print(
                record.id,
                record.source,
                record.true_label,
                record.normalized_url,
            )

        # 7. Display recent predictions.
        print("\nRECENT MODEL PREDICTIONS:")

        predictions = (
            db.query(Verdict, URLRecord)
            .join(
                URLRecord,
                Verdict.url_id == URLRecord.id,
            )
            .order_by(Verdict.id.desc())
            .limit(5)
            .all()
        )

        for verdict, url in predictions:
            print({
                "url": url.normalized_url,
                "verdict": verdict.predicted_label,
                "confidence": round(
                    verdict.confidence_score, 4
                ),
                "model_version": verdict.model_version,
            })

        # 8. Display registered model information.
        print("\nREGISTERED MODEL VERSIONS:")

        model_versions = (
            db.query(ModelVersion)
            .order_by(ModelVersion.id.desc())
            .all()
        )

        for model in model_versions:
            print({
                "version": model.version,
                "name": model.model_name,
                "dataset_size": model.dataset_size,
                "accuracy": model.accuracy,
                "precision": model.precision,
                "recall": model.recall,
                "f1_score": model.f1_score,
                "model_path": model.model_path,
            })

        # 9. Check for orphaned foreign-key records.
        orphan_verdicts = (
            db.query(Verdict)
            .outerjoin(
                URLRecord,
                Verdict.url_id == URLRecord.id,
            )
            .filter(URLRecord.id.is_(None))
            .count()
        )

        orphan_reports = (
            db.query(Report)
            .outerjoin(
                URLRecord,
                Report.url_id == URLRecord.id,
            )
            .filter(URLRecord.id.is_(None))
            .count()
        )

        print("\nRELATIONSHIP CHECKS:")
        print("Orphaned verdict records:", orphan_verdicts)
        print("Orphaned report records:", orphan_reports)

        # 10. Run SQLite's own foreign-key integrity check.
        foreign_key_errors = db.execute(
            text("PRAGMA foreign_key_check")
        ).fetchall()

        print("SQLite foreign-key errors:", len(foreign_key_errors))

    print("\n========== VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    verify_database()
