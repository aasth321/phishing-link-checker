
"""Service for predictions and database history."""

from sqlalchemy.orm import Session

from app.database.models import URLRecord, Verdict
from app.ml.predict import predict_url


def classify_and_store(
    url: str,
    model,
    db: Session,
) -> dict:
    """
    Classify a URL and store its prediction in SQLite.

    Existing ground-truth labels are never overwritten.
    New API submissions have unknown true_label values.
    """

    result = predict_url(url, model)

    normalized_url = result["normalized_url"]

    try:
        record = (
            db.query(URLRecord)
            .filter(
                URLRecord.normalized_url == normalized_url
            )
            .one_or_none()
        )

        if record is None:
            record = URLRecord(
                original_url=url,
                normalized_url=normalized_url,
                source="api_submission",
                true_label=None,
            )

            db.add(record)
            db.flush()

        verdict_record = Verdict(
            url_id=record.id,
            predicted_label=result["verdict"],
            confidence_score=result["confidence"],
            model_version=result["model_version"],
        )

        db.add(verdict_record)
        db.commit()

        return result

    except Exception:
        db.rollback()
        raise

