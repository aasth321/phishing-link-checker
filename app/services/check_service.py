"""
Decide whether a URL is phishing, and save the result.

The decision is made in this order (first match wins):

  1. Blocklist       - the administrator marked it as phishing.
  2. Allowlist       - the administrator marked it as safe.
  3. Popular domain  - the site is one of the most popular domains.
  4. ML model        - the trained classifier decides.
"""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.data.preprocessing import get_hostname, normalize_url
from app.database.models import URLListEntry, URLRecord, Verdict
from app.ml.predict import predict_url
from app.services.domain_trust import find_trusted_domain


def find_list_entry(db: Session, normalized_url: str, hostname: str, list_type: str):
    """
    Return the first allow/block entry that matches the URL, or None.

    A "domain" entry such as example.com matches example.com and every
    subdomain (www.example.com, login.example.com). A "url" entry matches
    exactly one page.
    """
    entries = (
        db.query(URLListEntry)
        .filter(URLListEntry.list_type == list_type)
        .order_by(URLListEntry.id)
        .all()
    )

    for entry in entries:
        if entry.match_type == "url" and entry.value == normalized_url:
            return entry

        if entry.match_type == "domain" and (
            hostname == entry.value or hostname.endswith("." + entry.value)
        ):
            return entry

    return None


def decide(db: Session, normalized_url: str, model: dict | None, settings: dict) -> dict:
    """Apply the four decision steps and return the result (not saved)."""

    hostname = get_hostname(normalized_url)

    policy_result = {
        "phishing_probability": None,
        "confidence": None,
        "top_features": [],
        "model_version": "policy",
    }

    block_entry = find_list_entry(db, normalized_url, hostname, "block")
    if block_entry:
        return {
            **policy_result,
            "verdict": "phishing",
            "decision_source": "block_list",
            "reasons": [
                f"Matched blocklist entry '{block_entry.value}'.",
                *([block_entry.reason] if block_entry.reason else []),
            ],
        }

    allow_entry = find_list_entry(db, normalized_url, hostname, "allow")
    if allow_entry:
        return {
            **policy_result,
            "verdict": "legitimate",
            "decision_source": "allow_list",
            "reasons": [
                f"Matched allowlist entry '{allow_entry.value}'.",
                *([allow_entry.reason] if allow_entry.reason else []),
            ],
        }

    if settings["trust_popular_domains"]:
        trusted = find_trusted_domain(hostname, settings["trusted_domains"])
        if trusted:
            return {
                **policy_result,
                "verdict": "legitimate",
                "decision_source": "popular_domain",
                "reasons": [
                    f"{trusted} is one of the most popular websites "
                    "(Tranco top-sites list), so it was not sent to the model."
                ],
            }

    if model is None:
        # Never guess: without a model the API reports an error instead.
        raise RuntimeError("The ML model is not loaded.")

    prediction = predict_url(normalized_url, model, settings["threshold"])
    return {**prediction, "decision_source": "model"}


def check_and_store(
    db: Session,
    url: str,
    client: str,
    model: dict | None,
    settings: dict,
) -> dict:
    """Validate the URL, decide, save the result and return it."""

    normalized_url = normalize_url(url)
    if normalized_url is None:
        raise ValueError("Please provide a valid http:// or https:// URL.")

    result = decide(db, normalized_url, model, settings)

    record = (
        db.query(URLRecord)
        .filter(URLRecord.normalized_url == normalized_url)
        .one_or_none()
    )
    if record is None:
        record = URLRecord(
            original_url=url,
            normalized_url=normalized_url,
            hostname=get_hostname(normalized_url),
        )
        db.add(record)
        db.flush()  # gives the new record its id

    checked_at = datetime.now(timezone.utc)
    db.add(
        Verdict(
            url_id=record.id,
            predicted_label=result["verdict"],
            decision_source=result["decision_source"],
            phishing_probability=result["phishing_probability"],
            model_version=result["model_version"],
            client=client,
            created_at=checked_at,
        )
    )

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "url": url,
        "normalized_url": normalized_url,
        "is_phishing": result["verdict"] == "phishing",
        "threshold": settings["threshold"],
        "checked_at": checked_at,
        **result,
    }
