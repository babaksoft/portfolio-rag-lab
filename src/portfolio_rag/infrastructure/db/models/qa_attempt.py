"""Mapped storage for anonymous live attempts and their ranked evidence."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    DateTime,
    Double,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from portfolio_rag.infrastructure.db.models.base import Base


class QaAttemptModel(Base):
    """Retain a classified live execution for the diagnostics retention window.

    Attributes:
        id:
            Application-generated attempt UUID.
        created_at:
            Timezone-aware database timestamp assigned at insertion.
        correlation_id:
            Request lookup identifier, or null if unavailable.
        trace_id:
            Hexadecimal OpenTelemetry trace identifier, or null if unavailable.
        question:
            Original validated question.
        outcome:
            Answered, abstained, or failed.
        answer:
            Served text including citation markers, or null on failure.
        citation_ranks:
            Cited hit ranks in response order, empty on abstention or failure.
        proposal:
            Parsed provider proposal before validation, or null if unavailable.
        execution:
            Index and settings snapshots, timings in milliseconds, provider usage,
            and available abstention or failure metadata.
    """

    __tablename__ = "qa_attempts"
    __table_args__ = (
        CheckConstraint(
            "outcome IN ('answered', 'abstained', 'failed')", name="qa_attempt_outcome"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, comment="Attempt UUID.")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
        comment="Database insertion timestamp used for retention and recency.",
    )
    correlation_id: Mapped[str | None] = mapped_column(
        String(64), index=True, comment="Request correlation identifier, if available."
    )
    trace_id: Mapped[str | None] = mapped_column(
        String(32), comment="Hexadecimal OpenTelemetry trace identifier, if available."
    )
    question: Mapped[str] = mapped_column(
        String(2048), comment="Original validated question."
    )
    outcome: Mapped[str] = mapped_column(
        String(16), comment="Answered, abstained, or failed."
    )
    answer: Mapped[str | None] = mapped_column(
        Text, comment="Served text with citation markers, null on failure."
    )
    citation_ranks: Mapped[list[int]] = mapped_column(
        ARRAY(Integer), comment="One-based cited hit ranks in response order."
    )
    proposal: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True),
        comment="Parsed provider proposal before citation checks, if available.",
    )
    execution: Mapped[dict[str, Any]] = mapped_column(
        JSONB, comment="Captured settings, index, timings, usage and reason codes."
    )


class QaRetrievalHitModel(Base):
    """Immutable snapshot of one ranked hit in an attempt.

    Attributes:
        attempt_id:
            Parent attempt, whose deletion also removes this hit.
        rank:
            One-based rank and request-local citation identifier.
        source_id:
            Stable corpus source identifier.
        start_line:
            First one-based line in the source artifact.
        end_line:
            Last inclusive line in the source artifact.
        origin_url:
            Commit-pinned source URL.
        text:
            Exact retrieved excerpt.
        distance:
            Cosine distance, or null when unavailable.
        fusion_score:
            Weighted reciprocal rank fusion score, or null when unavailable.
        submitted:
            Whether the excerpt was sent to generation, or null if unknown.
    """

    __tablename__ = "qa_retrieval_hits"
    __table_args__ = (
        CheckConstraint("rank >= 1", name="qa_hit_positive_rank"),
        CheckConstraint(
            "start_line >= 1 AND end_line >= start_line", name="qa_hit_line_range"
        ),
    )

    attempt_id: Mapped[UUID] = mapped_column(
        ForeignKey("qa_attempts.id", ondelete="CASCADE"),
        primary_key=True,
        comment="Owning attempt UUID. Deletion cascades to its evidence.",
    )
    rank: Mapped[int] = mapped_column(primary_key=True, comment="One-based hit rank.")
    source_id: Mapped[str] = mapped_column(String(256), comment="Corpus source ID.")
    start_line: Mapped[int] = mapped_column(comment="First one-based source line.")
    end_line: Mapped[int] = mapped_column(comment="Last inclusive source line.")
    origin_url: Mapped[str] = mapped_column(Text, comment="Commit-pinned source URL.")
    text: Mapped[str] = mapped_column(Text, comment="Exact ranked excerpt.")
    distance: Mapped[float | None] = mapped_column(
        Double, comment="Cosine distance, null when unavailable."
    )
    fusion_score: Mapped[float | None] = mapped_column(
        Double, comment="Reciprocal rank fusion score, null when unavailable."
    )
    submitted: Mapped[bool | None] = mapped_column(
        comment="Whether sent to generation, null if submission state is unknown."
    )
