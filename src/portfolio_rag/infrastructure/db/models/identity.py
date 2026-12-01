"""Mapped persistence model for internal identities."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from portfolio_rag.infrastructure.db.models.base import Base


class IdentityModel(Base):
    """Persist a stable internal identifier for one Cognito subject.

    Attributes:
        id:
            Internal UUID assigned during initial resolution and retained across updates.
        external_subject:
            Non-null unique Cognito subject, up to 128 characters.
        email:
            Most recently resolved verified email, up to 320 characters, or null.
        created_at:
            Timezone-aware timestamp set by PostgreSQL on insertion.
        updated_at:
            Timezone-aware timestamp initialized on insertion and refreshed on update.
    """

    __tablename__ = "identities"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
        comment="Stable internal UUID assigned at first resolution.",
    )
    external_subject: Mapped[str] = mapped_column(
        String(128), unique=True, comment="Unique subject identifier from Cognito."
    )
    email: Mapped[str | None] = mapped_column(
        String(320),
        nullable=True,
        comment="Verified email from the latest resolution, if present.",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        comment="Database timestamp when the identity was first recorded.",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        comment="Database timestamp of the most recent identity resolution.",
    )
