"""Document identity and retrieval columns in PostgreSQL.

Revision ID: 20261201_04
Revises: 20261129_03
Created: 2026-12-01
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20261201_04"
down_revision: str | Sequence[str] | None = "20261129_03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_COLUMN_COMMENTS = {
    "identities": {
        "id": "Stable internal UUID assigned at first resolution.",
        "external_subject": "Unique subject identifier from Cognito.",
        "email": "Verified email from the latest resolution, if present.",
        "created_at": "Database timestamp when the identity was first recorded.",
        "updated_at": "Database timestamp of the most recent identity resolution.",
    },
    "retrieval_indexes": {
        "index_id": "Hexadecimal SHA-256 digest of the build configuration.",
        "specification": "Corpus version, chunking revision, embedding model, and dimensions.",
        "built_at": "Database timestamp for the transaction that published the build.",
    },
    "active_retrieval_index": {
        "slot": "Fixed key of 1 for the single database-wide active index pointer.",
        "index_id": "Complete retrieval build selected as active.",
        "activated_at": "Database timestamp when the current build was last activated.",
    },
    "evidence_chunks": {
        "index_id": "Retrieval build that owns the evidence chunk.",
        "source_id": "Stable source identifier from the corpus manifest.",
        "start_line": "One-based first line of the excerpt in the artifact Markdown.",
        "end_line": "One-based inclusive last line of the excerpt in the artifact Markdown.",
        "origin_url": "Public URL pinned to the source commit.",
        "text": "Verbatim Markdown excerpt for the stored line range.",
        "embedding": "Document vector in the owning build's embedding space.",
    },
}


def upgrade() -> None:
    """Add comments to the existing mapped columns."""
    for table_name, columns in _COLUMN_COMMENTS.items():
        for column_name, comment in columns.items():
            op.alter_column(table_name, column_name, comment=comment)


def downgrade() -> None:
    """Remove the comments introduced by this revision."""
    for table_name, columns in _COLUMN_COMMENTS.items():
        for column_name in columns:
            op.alter_column(table_name, column_name, comment=None)
