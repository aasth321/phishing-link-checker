
"""Day 2 URL classification with allow/block list overrides."""

from sqlalchemy.orm import Session

from app.data.preprocessing import normalize_url
from app.database.models import URLRecord, Verdict, URLListEntry
from app.ml.prediction_cache import get_cached_day2_prediction

def classify_day2_and_store(
    url: str,
    model,
    db: Session,
) -> dict:
    """
    Apply exact-URL list overrides before ML prediction.

    Priority:
        1. Block list
        2. Allow list
        3. Day 2 machine learning model

    List matching uses normalized, exact URLs.
    It does not apply automatically to subdomains or sibling paths.
    """

    normalized_url = normalize_url(url)

    if normalized_url is None:
        raise ValueError("Invalid HTTP or HTTPS URL.")

    # Find an exact normalized URL match.
    entries = (
        db.query(URLListEntry)
        .filter(URLListEntry.url == normalized_url)
        .all()
    )

    entry_by_type = {
        entry.list_type: entry
        for entry in entries
    }

    block_entry = entry_by_type.get("block")
    allow_entry = entry_by_type.get("allow")

    explanation = None

    # Block list has the highest priority.
    if block_entry is not None:
        verdict = "phishing"
        confidence = 1.0
        phishing_probability = None
        decision_source = "block_list"
        confidence_type = "policy_override"
        model_version = "policy-override:block-list"

        reason = block_entry.reason or (
            "URL matched an administrator-maintained block list."
        )

        reasons = [
            reason,
            "Block-list policy overrode the machine learning prediction.",
        ]

    # Allow list applies only when there is no block-list match.
    elif allow_entry is not None:
        verdict = "legitimate"
        confidence = 1.0
        phishing_probability = None
        decision_source = "allow_list"
        confidence_type = "policy_override"
        model_version = "policy-override:allow-list"

        reason = allow_entry.reason or (
            "URL matched an administrator-maintained allow list."
        )

        reasons = [
            reason,
            "Allow-list policy overrode the machine learning prediction.",
        ]

    # Otherwise, use the actual Day 2 classifier.
    else:
        if model is None:
            raise RuntimeError("Day 2 machine learning model is unavailable.")

        ml_result = get_cached_day2_prediction(
          normalized_url,
           model,
        )

        verdict = ml_result["verdict"]
        confidence = ml_result["confidence"]
        phishing_probability = ml_result["phishing_probability"]
        decision_source = "model"
        confidence_type = "model_probability"
        model_version = ml_result["model_version"]
        explanation = ml_result["explanation"]

        reasons = explanation["reasons"]

    # Find or create the URL database record.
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

    # Store every prediction, including policy overrides.
    # Confidence 1.0 for an override means policy certainty,
    # NOT a 100% ML probability.
    saved_version = (
        ml_result["model_version"]
        if decision_source == "model"
        else model_version
    )

    prediction = Verdict(
        url_id=record.id,
        predicted_label=verdict,
        confidence_score=confidence,
        model_version=saved_version,
    )

    try:
        db.add(prediction)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "url": url,
        "normalized_url": normalized_url,
        "verdict": verdict,
        "is_phishing": verdict == "phishing",
        "confidence": confidence,
        "confidence_type": confidence_type,
        "phishing_probability": phishing_probability,
        "model_version": model_version,
        "decision_source": decision_source,
        "reasons": reasons,
        "explanation": explanation,
    }
