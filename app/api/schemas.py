
"""Pydantic schemas for URL classification API."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.data.preprocessing import normalize_url


class URLCheckRequest(BaseModel):
    """Incoming URL classification request."""

    url: str = Field(
        ...,
        min_length=1,
        max_length=4096,
        description="HTTP or HTTPS URL to classify",
    )

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        if normalize_url(value) is None:
            raise ValueError("Please provide a valid HTTP or HTTPS URL.")

        return value.strip()


class URLCheckResponse(BaseModel):
    """Structured model prediction response."""

    url: str
    normalized_url: str

    verdict: Literal["phishing", "legitimate"]

    is_phishing: bool

    confidence: float

    phishing_probability: float

    model_version: str

    reasons: list[str]
