"""Public endpoints: health status and URL checking (used by the extension)."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.schemas import CheckRequest, CheckResponse
from app.core.security import check_rate_limit
from app.database.connection import get_db
from app.services.check_service import check_and_store

logger = logging.getLogger(__name__)

router = APIRouter(tags=["URL checking"])


def get_settings(request: Request) -> dict:
    """Detection settings prepared when the app started (see main.py)."""
    return request.app.state.settings


@router.get("/health")
def health(request: Request, db: Session = Depends(get_db)):
    """Report whether the API, database and model are working."""

    try:
        db.execute(text("SELECT 1"))
        database = "connected"
    except SQLAlchemyError:
        logger.exception("Database health check failed")
        database = "unavailable"

    model = request.app.state.model
    model_loaded = model is not None

    return {
        "status": "healthy" if model_loaded and database == "connected" else "degraded",
        "api": "running",
        "database": database,
        "model_loaded": model_loaded,
        "model_version": model["info"].get("model_version") if model_loaded else None,
        "threshold": request.app.state.settings["threshold"],
    }


@router.post(
    "/api/check",
    response_model=CheckResponse,
    dependencies=[Depends(check_rate_limit)],
    responses={
        422: {"description": "Invalid URL"},
        429: {"description": "Too many requests"},
        503: {"description": "Model not loaded"},
    },
)
def check_url(
    payload: CheckRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: dict = Depends(get_settings),
):
    """
    Check whether a URL looks like phishing.

    The URL is analysed as text only. The server never opens the website,
    so it cannot be tricked into connecting to internal systems (SSRF).
    """
    try:
        return check_and_store(
            db=db,
            url=payload.url,
            client=payload.client,
            model=request.app.state.model,
            settings=settings,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except SQLAlchemyError as error:
        logger.exception("Could not save the check result")
        raise HTTPException(status_code=500, detail="Could not save the result.") from error
