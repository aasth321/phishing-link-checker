"""Database tables (SQLAlchemy models)."""

from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


def utc_now() -> datetime:
    """Current time in UTC."""
    return datetime.now(timezone.utc)


class URLRecord(Base):
    """One row per unique URL that has been checked."""

    __tablename__ = "urls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    original_url: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_url: Mapped[str] = mapped_column(Text, unique=True, index=True, nullable=False)
    hostname: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    verdicts = relationship("Verdict", back_populates="url", cascade="all, delete-orphan")


class Verdict(Base):
    """One row per check: the result for a URL at a point in time."""

    __tablename__ = "verdicts"
    __table_args__ = (
        CheckConstraint("predicted_label IN ('phishing', 'legitimate')", name="check_label"),
        CheckConstraint(
            "phishing_probability IS NULL OR "
            "(phishing_probability >= 0 AND phishing_probability <= 1)",
            name="check_probability",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    url_id: Mapped[int] = mapped_column(ForeignKey("urls.id"), index=True, nullable=False)
    predicted_label: Mapped[str] = mapped_column(String(20), nullable=False)

    # "model", "allow_list", "block_list" or "popular_domain".
    decision_source: Mapped[str] = mapped_column(String(30), nullable=False)

    # Only filled for model decisions; list rules have no probability.
    phishing_probability: Mapped[float | None] = mapped_column(Float, nullable=True)

    model_version: Mapped[str] = mapped_column(String(80), nullable=False)

    # Who asked: "extension", "dashboard" or "api".
    client: Mapped[str] = mapped_column(String(20), default="api", nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, index=True
    )

    url = relationship("URLRecord", back_populates="verdicts")


class URLListEntry(Base):
    """Allowlist and blocklist entries managed by the administrator."""

    __tablename__ = "lists"
    __table_args__ = (
        CheckConstraint("list_type IN ('allow', 'block')", name="check_list_type"),
        CheckConstraint("match_type IN ('domain', 'url')", name="check_match_type"),
        UniqueConstraint("value", "list_type", name="unique_value_list_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # A domain ("example.com") or a full normalized URL.
    value: Mapped[str] = mapped_column(Text, nullable=False)

    list_type: Mapped[str] = mapped_column(String(10), nullable=False)

    # "domain" matches the domain and all its subdomains;
    # "url" matches exactly one page.
    match_type: Mapped[str] = mapped_column(String(10), nullable=False)

    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ModelVersion(Base):
    """Training results of each model version (filled by the retraining script)."""

    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    model_name: Mapped[str] = mapped_column(String(150), nullable=False)
    training_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    dataset_size: Mapped[int] = mapped_column(Integer, nullable=False)
    accuracy: Mapped[float | None] = mapped_column(Float)
    precision: Mapped[float | None] = mapped_column(Float)
    recall: Mapped[float | None] = mapped_column(Float)
    f1_score: Mapped[float | None] = mapped_column(Float)
    model_path: Mapped[str] = mapped_column(Text, nullable=False)
