"""Add anonymous live Q&A diagnostics.

Revision ID: 20261226_05
Revises: 20261201_04
Created: 2026-12-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "20261226_05"
down_revision: str | Sequence[str] | None = "20261201_04"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create attempts and their ordered, cascading hit snapshots."""
    op.create_table(
        "qa_attempts",
        sa.Column("id", sa.Uuid(), primary_key=True, comment="Attempt UUID."),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            comment="Database insertion timestamp used for retention and recency.",
        ),
        sa.Column(
            "correlation_id",
            sa.String(64),
            comment="Request correlation identifier, if available.",
        ),
        sa.Column(
            "trace_id",
            sa.String(32),
            comment="Hexadecimal OpenTelemetry trace identifier, if available.",
        ),
        sa.Column(
            "question",
            sa.String(2048),
            nullable=False,
            comment="Original validated question.",
        ),
        sa.Column(
            "outcome",
            sa.String(16),
            nullable=False,
            comment="Answered, abstained, or failed.",
        ),
        sa.Column(
            "answer",
            sa.Text(),
            comment="Served text with citation markers, null on failure.",
        ),
        sa.Column(
            "citation_ranks",
            sa.ARRAY(sa.Integer()),
            nullable=False,
            comment="One-based cited hit ranks in response order.",
        ),
        sa.Column(
            "proposal",
            postgresql.JSONB(none_as_null=True),
            comment="Parsed provider proposal before citation checks, if available.",
        ),
        sa.Column(
            "execution",
            postgresql.JSONB(),
            nullable=False,
            comment="Captured settings, index, timings, usage and reason codes.",
        ),
        sa.CheckConstraint(
            "outcome IN ('answered', 'abstained', 'failed')", name="qa_attempt_outcome"
        ),
    )
    op.create_index("ix_qa_attempts_created_at", "qa_attempts", ["created_at"])
    op.create_index("ix_qa_attempts_correlation_id", "qa_attempts", ["correlation_id"])
    op.create_table(
        "qa_retrieval_hits",
        sa.Column(
            "attempt_id",
            sa.Uuid(),
            sa.ForeignKey("qa_attempts.id", ondelete="CASCADE"),
            primary_key=True,
            comment="Owning attempt UUID. Deletion cascades to its evidence.",
        ),
        sa.Column(
            "rank", sa.Integer(), primary_key=True, comment="One-based hit rank."
        ),
        sa.Column(
            "source_id", sa.String(256), nullable=False, comment="Corpus source ID."
        ),
        sa.Column(
            "start_line",
            sa.Integer(),
            nullable=False,
            comment="First one-based source line.",
        ),
        sa.Column(
            "end_line",
            sa.Integer(),
            nullable=False,
            comment="Last inclusive source line.",
        ),
        sa.Column(
            "origin_url", sa.Text(), nullable=False, comment="Commit-pinned source URL."
        ),
        sa.Column("text", sa.Text(), nullable=False, comment="Exact ranked excerpt."),
        sa.Column(
            "distance", sa.Double(), comment="Cosine distance, null when unavailable."
        ),
        sa.Column(
            "fusion_score",
            sa.Double(),
            comment="Reciprocal rank fusion score, null when unavailable.",
        ),
        sa.Column(
            "submitted",
            sa.Boolean(),
            comment="Whether sent to generation, null if submission state is unknown.",
        ),
        sa.CheckConstraint("rank >= 1", name="qa_hit_positive_rank"),
        sa.CheckConstraint(
            "start_line >= 1 AND end_line >= start_line", name="qa_hit_line_range"
        ),
    )


def downgrade() -> None:
    """Remove live diagnostic storage and its indexes."""
    op.drop_table("qa_retrieval_hits")
    op.drop_table("qa_attempts")
