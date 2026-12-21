
"""Request and response schemas for Day 2 APIs."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.data.preprocessing import normalize_url


class Day2URLCheckRequest(BaseModel):
    """Incoming Day 2 URL prediction request."""

    url: str = Field(
        ...,
        min_length=1,
        max_length=4096,
    )

    @field_validator("url")
    @classmethod
    def validate_url(cls, value):
        if normalize_url(value) is None:
            raise ValueError("Invalid HTTP or HTTPS URL.")

        return value.strip()


class Day2URLCheckResponse(BaseModel):
    """Day 2 model or policy-based prediction response."""

    url: str
    normalized_url: str
    verdict: Literal["phishing", "legitimate"]
    is_phishing: bool

    confidence: float
    confidence_type: Literal[
        "model_probability",
        "policy_override",
    ]

    phishing_probability: float | None

    model_version: str

    decision_source: Literal[
        "model",
        "allow_list",
        "block_list",
    ]

    reasons: list[str]
    explanation: dict | None


class ListEntryCreate(BaseModel):
    """Create or update an allow/block list entry."""

    url: str = Field(
        ...,
        min_length=1,
        max_length=4096,
    )

    list_type: Literal["allow", "block"]

    reason: str | None = Field(
        default=None,
        max_length=500,
    )

    @field_validator("url")
    @classmethod
    def normalize_list_url(cls, value):
        normalized = normalize_url(value)

        if normalized is None:
            raise ValueError("Enter a valid HTTP or HTTPS URL.")

        return normalized


class ListEntryResponse(BaseModel):
    """List entry returned by the API."""

    id: int
    url: str
    list_type: Literal["allow", "block"]
    reason: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
