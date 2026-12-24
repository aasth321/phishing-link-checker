"""Admin endpoints for the dashboard: statistics and history (API key required)."""

from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import admin_rate_limit, require_api_key
from app.database.connection import get_db
from app.database.models import URLListEntry, URLRecord, Verdict
from app.ml.prediction_cache import prediction_cache

router = APIRouter(
    prefix="/api",
    tags=["Dashboard"],
    dependencies=[Depends(require_api_key), Depends(admin_rate_limit)],
)


def as_utc(moment: datetime | None) -> datetime | None:
    """SQLite returns times without a time zone; they are stored in UTC."""
    if moment is not None and moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment


def history_row(record: URLRecord, verdict: Verdict) -> dict:
    """One history item as sent to the dashboard."""
    return {
        "id": verdict.id,
        "url": record.original_url,
        "hostname": record.hostname,
        "verdict": verdict.predicted_label,
        "decision_source": verdict.decision_source,
        "phishing_probability": verdict.phishing_probability,
        "model_version": verdict.model_version,
        "client": verdict.client,
        "created_at": as_utc(verdict.created_at),
    }


@router.get("/auth/verify")
def verify_key():
    """Used by the dashboard login: succeeds only with a valid API key."""
    return {"valid": True}


@router.get("/stats")
def get_stats(request: Request, db: Session = Depends(get_db)):
    """Numbers and recent activity for the dashboard overview."""

    def count_checks(*conditions) -> int:
        return db.query(func.count(Verdict.id)).filter(*conditions).scalar() or 0

    total = count_checks()
    phishing = count_checks(Verdict.predicted_label == "phishing")

    by_source = dict(
        db.query(Verdict.decision_source, func.count(Verdict.id))
        .group_by(Verdict.decision_source)
        .all()
    )
    by_client = dict(
        db.query(Verdict.client, func.count(Verdict.id)).group_by(Verdict.client).all()
    )

    # Checks per day for the last 7 days (dates in UTC).
    today = datetime.now(timezone.utc).date()
    first_day = today - timedelta(days=6)
    daily = {
        (first_day + timedelta(days=offset)).isoformat(): {"phishing": 0, "legitimate": 0}
        for offset in range(7)
    }
    rows = (
        db.query(
            func.date(Verdict.created_at),
            Verdict.predicted_label,
            func.count(Verdict.id),
        )
        .filter(
            Verdict.created_at
            >= datetime.combine(first_day, datetime.min.time(), tzinfo=timezone.utc)
        )
        .group_by(func.date(Verdict.created_at), Verdict.predicted_label)
        .all()
    )
    for day, label, count in rows:
        if str(day) in daily:
            daily[str(day)][label] = count

    top_phishing_hosts = (
        db.query(URLRecord.hostname, func.count(Verdict.id).label("count"))
        .join(Verdict, Verdict.url_id == URLRecord.id)
        .filter(Verdict.predicted_label == "phishing")
        .group_by(URLRecord.hostname)
        .order_by(func.count(Verdict.id).desc())
        .limit(5)
        .all()
    )

    recent = (
        db.query(URLRecord, Verdict)
        .join(Verdict, Verdict.url_id == URLRecord.id)
        .order_by(Verdict.id.desc())
        .limit(8)
        .all()
    )

    last_extension_check = (
        db.query(func.max(Verdict.created_at)).filter(Verdict.client == "extension").scalar()
    )

    list_counts = dict(
        db.query(URLListEntry.list_type, func.count(URLListEntry.id))
        .group_by(URLListEntry.list_type)
        .all()
    )

    model = request.app.state.model
    model_info = model["info"] if model else {}

    return {
        "totals": {
            "checks": total,
            "phishing": phishing,
            "legitimate": total - phishing,
            "unique_urls": db.query(func.count(URLRecord.id)).scalar() or 0,
            "allowlist_entries": list_counts.get("allow", 0),
            "blocklist_entries": list_counts.get("block", 0),
        },
        "by_decision_source": by_source,
        "by_client": by_client,
        "daily": [{"date": day, **counts} for day, counts in daily.items()],
        "top_phishing_hosts": [
            {"hostname": hostname, "count": count} for hostname, count in top_phishing_hosts
        ],
        "recent_activity": [history_row(record, verdict) for record, verdict in recent],
        "extension": {"last_check_at": as_utc(last_extension_check)},
        "model": {
            "loaded": model is not None,
            "version": model_info.get("model_version"),
            "trained_at": model_info.get("trained_at"),
            "threshold": request.app.state.settings["threshold"],
            "test_metrics": model_info.get("test_metrics"),
            "trusted_domains": len(request.app.state.settings["trusted_domains"]),
            "popular_domain_rule": request.app.state.settings["trust_popular_domains"],
        },
        "cache": prediction_cache.stats(),
    }


@router.get("/history")
def get_history(
    search: str | None = Query(default=None, max_length=200),
    verdict: Literal["phishing", "legitimate"] | None = None,
    decision_source: Literal["model", "allow_list", "block_list", "popular_domain"] | None = None,
    client: Literal["extension", "dashboard", "api"] | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Checked URLs, newest first, with search, filters and paging."""

    query = db.query(URLRecord, Verdict).join(Verdict, Verdict.url_id == URLRecord.id)

    if search:
        query = query.filter(
            URLRecord.normalized_url.contains(search.strip(), autoescape=True)
        )
    if verdict:
        query = query.filter(Verdict.predicted_label == verdict)
    if decision_source:
        query = query.filter(Verdict.decision_source == decision_source)
    if client:
        query = query.filter(Verdict.client == client)

    total = query.count()
    rows = query.order_by(Verdict.id.desc()).offset(offset).limit(limit).all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [history_row(record, item) for record, item in rows],
    }
