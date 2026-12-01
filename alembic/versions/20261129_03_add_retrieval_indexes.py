"""Store immutable retrieval builds and the active index pointer."""

from collections.abc import Sequence

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector  # type: ignore[import-untyped]
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision: str = "20261129_03"
down_revision: str | Sequence[str] | None = "20261122_02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the build, evidence, and active pointer tables."""
    op.create_table(
        "retrieval_indexes",
        sa.Column("index_id", sa.String(64), primary_key=True),
        sa.Column("specification", JSONB, nullable=False),
        sa.Column(
            "built_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_table(
        "evidence_chunks",
        sa.Column(
            "index_id",
            sa.String(64),
            sa.ForeignKey("retrieval_indexes.index_id"),
            primary_key=True,
        ),
        sa.Column("source_id", sa.String(256), primary_key=True),
        sa.Column("start_line", sa.Integer, primary_key=True),
        sa.Column("end_line", sa.Integer, nullable=False),
        sa.Column("origin_url", sa.Text, nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("embedding", Vector(1536), nullable=False),
        sa.CheckConstraint(
            "start_line >= 1 AND end_line >= start_line", name="evidence_line_range"
        ),
    )
    op.create_table(
        "active_retrieval_index",
        sa.Column("slot", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column(
            "index_id",
            sa.String(64),
            sa.ForeignKey("retrieval_indexes.index_id"),
            nullable=False,
        ),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("slot = 1", name="active_retrieval_single_slot"),
    )


def downgrade() -> None:
    """Remove the retrieval tables in dependency order."""
    op.drop_table("active_retrieval_index")
    op.drop_table("evidence_chunks")
    op.drop_table("retrieval_indexes")
