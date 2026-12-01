"""Mapped storage for immutable retrieval builds and their active pointer."""

from datetime import datetime

from pgvector.sqlalchemy import Vector  # type: ignore[import-untyped]
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from portfolio_rag.application import EMBEDDING_DIMENSIONS
from portfolio_rag.infrastructure.db.models.base import Base


class RetrievalIndexModel(Base):
    """One complete build and the configuration used to create it.

    Attributes:
        index_id:
            SHA-256 identity of the build configuration.
        specification:
            Corpus version, chunking revision, embedding model, and dimensions.
        built_at:
            Database timestamp for the transaction that published the build.
    """

    __tablename__ = "retrieval_indexes"

    index_id: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
        comment="Hexadecimal SHA-256 digest of the build configuration.",
    )
    specification: Mapped[dict[str, str | int]] = mapped_column(
        JSONB,
        comment="Corpus version, chunking revision, embedding model, and dimensions.",
    )
    built_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        comment="Database timestamp for the transaction that published the build.",
    )


class EvidenceChunkModel(Base):
    """A citable, embedded Markdown range inside a complete build.

    Attributes:
        index_id:
            Owning build, part of the chunk key.
        source_id:
            Stable corpus manifest ID, part of the chunk key.
        start_line:
            One-based first line in the artifact Markdown, part of the chunk key.
        end_line:
            Inclusive end of the line range.
        origin_url:
            Public commit-pinned source provenance.
        text:
            Verbatim excerpt.
        embedding:
            Document vector in the owning build's embedding space.
    """

    __tablename__ = "evidence_chunks"
    __table_args__ = (
        CheckConstraint(
            "start_line >= 1 AND end_line >= start_line", name="evidence_line_range"
        ),
    )

    index_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("retrieval_indexes.index_id"),
        primary_key=True,
        comment="Retrieval build that owns the evidence chunk.",
    )
    source_id: Mapped[str] = mapped_column(
        String(256),
        primary_key=True,
        comment="Stable source identifier from the corpus manifest.",
    )
    start_line: Mapped[int] = mapped_column(
        primary_key=True,
        comment="One-based first line of the excerpt in the artifact Markdown.",
    )
    end_line: Mapped[int] = mapped_column(
        comment="One-based inclusive last line of the excerpt in the artifact Markdown."
    )
    origin_url: Mapped[str] = mapped_column(
        Text, comment="Public URL pinned to the source commit."
    )
    text: Mapped[str] = mapped_column(
        Text, comment="Verbatim Markdown excerpt for the stored line range."
    )
    embedding: Mapped[list[float]] = mapped_column(
        Vector(EMBEDDING_DIMENSIONS),
        comment="Document vector in the owning build's embedding space.",
    )


class ActiveRetrievalIndexModel(Base):
    """One database-wide pointer to a complete build.

    Attributes:
        slot:
            Fixed primary key 1, allowing at most one active index.
        index_id:
            Selected complete build.
        activated_at:
            Database timestamp of the most recent activation.
    """

    __tablename__ = "active_retrieval_index"
    __table_args__ = (CheckConstraint("slot = 1", name="active_retrieval_single_slot"),)

    slot: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=False,
        comment="Fixed key of 1 for the single database-wide active index pointer.",
    )
    index_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("retrieval_indexes.index_id"),
        comment="Complete retrieval build selected as active.",
    )
    activated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        comment="Database timestamp when the current build was last activated.",
    )
