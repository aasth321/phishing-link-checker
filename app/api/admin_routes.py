
"""Admin dashboard statistics and URL history APIs."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import URLRecord, Verdict, URLListEntry
from app.ml.prediction_cache import get_prediction_cache_stats

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/admin",
    tags=["Admin Dashboard"],
)


@router.get("/overview")
def get_admin_overview(
    request: Request,
    db: Session = Depends(get_db),
):
    """Return dashboard statistics and recent URL activity."""

    try:
        total_checks = (
            db.query(func.count(Verdict.id)).scalar() or 0
        )

        phishing_count = (
            db.query(func.count(Verdict.id))
            .filter(Verdict.predicted_label == "phishing")
            .scalar() or 0
        )

        legitimate_count = (
            db.query(func.count(Verdict.id))
            .filter(Verdict.predicted_label == "legitimate")
            .scalar() or 0
        )

        allowlist_count = (
            db.query(func.count(URLListEntry.id))
            .filter(URLListEntry.list_type == "allow")
            .scalar() or 0
        )

        blocklist_count = (
            db.query(func.count(URLListEntry.id))
            .filter(URLListEntry.list_type == "block")
            .scalar() or 0
        )

        recent_records = (
            db.query(URLRecord, Verdict)
            .join(Verdict, URLRecord.id == Verdict.url_id)
            .order_by(Verdict.created_at.desc())
            .limit(10)
            .all()
        )

        recent_activity = [
            {
                "url": url.original_url,
                "normalized_url": url.normalized_url,
                "verdict": verdict.predicted_label,
                "confidence": verdict.confidence_score,
                "model_version": verdict.model_version,
                "created_at": verdict.created_at.isoformat(),
            }
            for url, verdict in recent_records
        ]

        return {
            "statistics": {
                "total_checks": total_checks,
                "phishing_detected": phishing_count,
                "legitimate_urls": legitimate_count,
                "allowlist_entries": allowlist_count,
                "blocklist_entries": blocklist_count,
            },
            "recent_activity": recent_activity,
            "system_status": {
                "api": "running",
                "database": "connected",
                "day2_model_loaded": (
                    getattr(request.app.state, "day2_model", None)
                    is not None
                ),
            },
            "cache": get_prediction_cache_stats(),
        }

    except SQLAlchemyError as exc:
        logger.exception("Admin dashboard database query failed")
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve dashboard statistics.",
        ) from exc


@router.get("/history")
def get_admin_history(
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """Return recent URL classification history."""

    if not 1 <= limit <= 200:
        raise HTTPException(
            status_code=422,
            detail="Limit must be between 1 and 200.",
        )

    try:
        records = (
            db.query(URLRecord, Verdict)
            .join(Verdict, URLRecord.id == Verdict.url_id)
            .order_by(Verdict.created_at.desc())
            .limit(limit)
            .all()
        )

        return [
            {
                "url": url.original_url,
                "verdict": verdict.predicted_label,
                "confidence": verdict.confidence_score,
                "model_version": verdict.model_version,
                "created_at": verdict.created_at.isoformat(),
            }
            for url, verdict in records
        ]

    except SQLAlchemyError as exc:
        logger.exception("Admin history query failed")
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve URL history.",
        ) from exc
