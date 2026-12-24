"""Admin endpoints for the allowlist and blocklist (API key required)."""

import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.schemas import ListEntryCreate, ListEntryResponse, parse_list_value
from app.core.security import admin_rate_limit, require_api_key
from app.database.connection import get_db
from app.database.models import URLListEntry

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/lists",
    tags=["Allowlist and blocklist"],
    dependencies=[Depends(require_api_key), Depends(admin_rate_limit)],
)


@router.get("", response_model=list[ListEntryResponse])
def get_entries(
    list_type: Literal["allow", "block"] | None = None,
    db: Session = Depends(get_db),
):
    """Return list entries, optionally only the allowlist or blocklist."""
    query = db.query(URLListEntry)
    if list_type:
        query = query.filter(URLListEntry.list_type == list_type)
    return query.order_by(URLListEntry.id.desc()).all()


@router.post("", response_model=ListEntryResponse, status_code=status.HTTP_201_CREATED)
def add_entry(payload: ListEntryCreate, db: Session = Depends(get_db)):
    """
    Add a domain or URL to a list.

    Adding the same value again updates its reason. A value cannot be on
    both lists at once: adding it to one list removes it from the other.
    """
    try:
        value, match_type = parse_list_value(payload.value)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    try:
        other_list = "block" if payload.list_type == "allow" else "allow"
        db.query(URLListEntry).filter(
            URLListEntry.value == value, URLListEntry.list_type == other_list
        ).delete()

        entry = (
            db.query(URLListEntry)
            .filter(URLListEntry.value == value, URLListEntry.list_type == payload.list_type)
            .one_or_none()
        )
        if entry is None:
            entry = URLListEntry(
                value=value,
                list_type=payload.list_type,
                match_type=match_type,
                reason=payload.reason,
            )
            db.add(entry)
        else:
            entry.reason = payload.reason

        db.commit()
        db.refresh(entry)
        return entry

    except SQLAlchemyError as error:
        db.rollback()
        logger.exception("Could not save list entry")
        raise HTTPException(status_code=500, detail="Could not save the entry.") from error


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(entry_id: int, db: Session = Depends(get_db)):
    """Remove a list entry."""
    entry = db.get(URLListEntry, entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="List entry not found.")

    db.delete(entry)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
