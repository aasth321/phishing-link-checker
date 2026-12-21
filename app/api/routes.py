
"""FastAPI routes for health monitoring and URL checking."""

import logging
from app.ml.prediction_cache import get_prediction_cache_stats
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.schemas import URLCheckRequest, URLCheckResponse
from app.database.connection import get_db
from app.services.prediction_service import classify_and_store


logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health")
def health_check(
    request: Request,
    db: Session = Depends(get_db),
):
    """Check API, database and ML model availability."""

    model_loaded = getattr(
        request.app.state,
        "model",
        None,
    ) is not None

    try:
        db.execute(text("SELECT 1"))
        database_status = "connected"

    except SQLAlchemyError:
        logger.exception("Database health check failed")
        database_status = "unavailable"

    healthy = (
        model_loaded
        and database_status == "connected"
    )
    day2_model_loaded = (
        getattr(request.app.state, "day2_model", None) is not None
    )
    return {
        "status": "healthy" if healthy else "degraded",
        "api": "running",
        "database": database_status,
        "model_loaded": model_loaded,
        "day2_model_loaded": day2_model_loaded,
        "model_version": (
            request.app.state.model_version
            if model_loaded
            else None
        ),


    }


@router.post(
    "/api/v1/check",
    response_model=URLCheckResponse,
)
def check_url(
    payload: URLCheckRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Classify a URL and save its verdict history."""

    model = getattr(
        request.app.state,
        "model",
        None,
    )

    if model is None:
        raise HTTPException(
            status_code=503,
            detail="ML model is currently unavailable.",
        )

    try:
        result = classify_and_store(
            url=payload.url,
            model=model,
            db=db,
        )

        return URLCheckResponse(
            **result,
            reasons=[
                "Classification generated using "
                "character-level TF-IDF URL features.",
                "Detailed feature-contribution explanations "
                "are not implemented in Day 1.",
            ],
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except SQLAlchemyError as exc:
        logger.exception("Database error during URL prediction")

        raise HTTPException(
            status_code=500,
            detail="Could not save prediction history.",
        ) from exc

    except Exception as exc:
        logger.exception("Unexpected prediction error")

        raise HTTPException(
            status_code=500,
            detail="URL prediction failed.",
        ) from exc
@router.get("/cache/stats")
def get_cache_stats():
    """Display Day 2 prediction cache statistics."""

    return get_prediction_cache_stats()
