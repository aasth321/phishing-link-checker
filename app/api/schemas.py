"""Request and response formats of the API (validated by Pydantic)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.data.preprocessing import MAX_URL_LENGTH, get_hostname, normalize_url

DecisionSource = Literal["model", "allow_list", "block_list", "popular_domain"]


class CheckRequest(BaseModel):
    """URL sent for checking."""

    url: str = Field(..., min_length=1, max_length=MAX_URL_LENGTH, examples=["https://example.com/"])
    client: Literal["extension", "dashboard", "api"] = "api"

    @field_validator("url")
    @classmethod
    def must_be_http_url(cls, value: str) -> str:
        if normalize_url(value) is None:
            raise ValueError("Please provide a valid http:// or https:// URL.")
        return value.strip()


class TopFeature(BaseModel):
    feature: str
    description: str
    contribution: float


class CheckResponse(BaseModel):
    """Result of a URL check."""

    url: str
    normalized_url: str
    verdict: Literal["phishing", "legitimate"]
    is_phishing: bool
    decision_source: DecisionSource
    phishing_probability: float | None = Field(
        description="Model probability that the URL is phishing (null for list rules)."
    )
    confidence: float | None = Field(
        description="Model probability for the given verdict (null for list rules)."
    )
    threshold: float
    model_version: str
    reasons: list[str]
    top_features: list[TopFeature]
    checked_at: datetime


class ListEntryCreate(BaseModel):
    """New allowlist or blocklist entry."""

    value: str = Field(
        ...,
        min_length=1,
        max_length=MAX_URL_LENGTH,
        description="A domain (example.com) or a full URL (https://example.com/login).",
    )
    list_type: Literal["allow", "block"]
    reason: str | None = Field(default=None, max_length=300)

    @field_validator("reason")
    @classmethod
    def blank_reason_is_none(cls, value: str | None) -> str | None:
        return value.strip() or None if value else None


def parse_list_value(value: str) -> tuple[str, str]:
    """
    Decide whether an entry is a whole domain or one exact page.

    "example.com" or "https://example.com/" -> ("example.com", "domain")
    "https://example.com/login?id=1"        -> (normalized URL, "url")
    A leading "www." is dropped from domains so they also cover the
    bare domain.
    """
    normalized = normalize_url(value)
    if normalized is None:
        raise ValueError("Enter a valid domain or http(s) URL.")

    path_and_query = normalized.split("/", 3)[3] if normalized.count("/") >= 3 else ""

    if path_and_query == "":
        hostname = get_hostname(normalized)
        if hostname.startswith("www."):
            hostname = hostname[4:]
        return hostname, "domain"

    return normalized, "url"


class ListEntryResponse(BaseModel):
    id: int
    value: str
    list_type: Literal["allow", "block"]
    match_type: Literal["domain", "url"]
    reason: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
