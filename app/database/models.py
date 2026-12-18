
"""SQLAlchemy models for the Phishing Link Checker."""

from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


def utc_now():
    """Return the current UTC time."""
    return datetime.now(timezone.utc)



class URLRecord(Base):
    """Stores collected original and normalized URLs."""

    __tablename__ = "urls"

    __table_args__ = (
    CheckConstraint(
        "true_label IS NULL OR true_label IN (0, 1)",
        name="check_url_true_label",
    ),
)

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    original_url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    normalized_url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        unique=True,
        index=True,
    )

    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    true_label: Mapped[int | None] = mapped_column(
    Integer,
    nullable=True,
)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    verdicts = relationship(
        "Verdict",
        back_populates="url",
        cascade="all, delete-orphan",
    )

    reports = relationship(
        "Report",
        back_populates="url",
    )



class Verdict(Base):
    """Stores URL classification results."""

    __tablename__ = "verdicts"

    __table_args__ = (
        CheckConstraint(
            "predicted_label IN ('phishing', 'legitimate')",
            name="check_predicted_label",
        ),
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="check_confidence",
        ),
        Index("idx_verdict_url_id", "url_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    url_id: Mapped[int] = mapped_column(
        ForeignKey("urls.id"),
        nullable=False,
    )

    predicted_label: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    confidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    model_version: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    url = relationship("URLRecord", back_populates="verdicts")


class URLListEntry(Base):
    """Stores administrator-maintained allow and block list entries."""

    __tablename__ = "lists"

    __table_args__ = (
        CheckConstraint(
            "list_type IN ('allow', 'block')",
            name="check_list_type",
        ),
        UniqueConstraint(
            "url",
            "list_type",
            name="unique_url_list_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    url: Mapped[str] = mapped_column(Text, nullable=False)

    list_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class Report(Base):
    """Stores reports associated with collected URLs."""

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    url_id: Mapped[int] = mapped_column(
        ForeignKey("urls.id"),
        nullable=False,
    )

    report_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    url = relationship("URLRecord", back_populates="reports")


class ModelVersion(Base):
    """Stores model versions and actual training evaluation results."""

    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    version: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
        unique=True,
    )

    model_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    training_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    dataset_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    accuracy: Mapped[float | None] = mapped_column(Float)

    precision: Mapped[float | None] = mapped_column(Float)

    recall: Mapped[float | None] = mapped_column(Float)

    f1_score: Mapped[float | None] = mapped_column(Float)

    model_path: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
