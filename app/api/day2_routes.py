
"""Day 2 prediction and allow/block list management APIs."""

import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.day2_schemas import (
    Day2URLCheckRequest,
    Day2URLCheckResponse,
    ListEntryCreate,
    ListEntryResponse,
)
from app.ml.prediction_cache import get_prediction_cache_stats
from app.database.connection import get_db
from app.database.models import URLListEntry
from app.services.day2_prediction_service import (
    classify_day2_and_store,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v2",
    tags=["Day 2 - Prediction and Lists"],
)


@router.post(
    "/check",
    response_model=Day2URLCheckResponse,
)
def check_day2_url(
    payload: Day2URLCheckRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Check a URL using list overrides and Day 2 ML."""

    model = getattr(
        request.app.state,
        "day2_model",
        None,
    )

    try:
        result = classify_day2_and_store(
            payload.url,
            model,
            db,
        )

        return Day2URLCheckResponse(**result)

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc

    except SQLAlchemyError as exc:
        logger.exception("Day 2 database error")

        raise HTTPException(
            status_code=500,
            detail="Could not save the prediction.",
        ) from exc

    except Exception as exc:
        logger.exception("Day 2 prediction failed")

        raise HTTPException(
            status_code=500,
            detail="Day 2 URL classification failed.",
        ) from exc


@router.post(
    "/lists",
    response_model=ListEntryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_list_entry(
    payload: ListEntryCreate,
    db: Session = Depends(get_db),
):
    """
    Add a URL to the allow or block list.

    Repeated additions of the same URL and list type
    update the existing reason instead of creating duplicates.
    """

    try:
        entry = (
            db.query(URLListEntry)
            .filter(
                URLListEntry.url == payload.url,
                URLListEntry.list_type == payload.list_type,
            )
            .one_or_none()
        )

        if entry is None:
            entry = URLListEntry(
                url=payload.url,
                list_type=payload.list_type,
                reason=payload.reason,
            )
            db.add(entry)

        else:
            entry.reason = payload.reason

        db.commit()
        db.refresh(entry)

        return entry

    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not save list entry")

        raise HTTPException(
            status_code=500,
            detail="Could not save the list entry.",
        ) from exc


@router.get(
    "/lists",
    response_model=list[ListEntryResponse],
)
def get_list_entries(
    list_type: str | None = Query(
        default=None,
        pattern="^(allow|block)$",
    ),
    db: Session = Depends(get_db),
):
    """Retrieve all list entries or filter by list type."""

    query = db.query(URLListEntry)

    if list_type is not None:
        query = query.filter(
            URLListEntry.list_type == list_type
        )

    return query.order_by(
        URLListEntry.id.desc()
    ).all()


@router.delete(
    "/lists/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_list_entry(
    entry_id: int,
    db: Session = Depends(get_db),
):
    """Delete an allow/block list entry."""

    entry = (
        db.query(URLListEntry)
        .filter(URLListEntry.id == entry_id)
        .one_or_none()
    )

    if entry is None:
        raise HTTPException(
            status_code=404,
            detail="List entry not found.",
        )

    db.delete(entry)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)
@router.get("/cache/stats")
def get_cache_stats():
    """Display Day 2 prediction cache statistics."""
    return get_prediction_cache_stats()