"""Exercise database readiness and identity persistence against PostgreSQL."""

import os
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio_rag.application.services import ResolveIdentityService
from portfolio_rag.domain import AuthenticatedPrincipal
from portfolio_rag.infrastructure.db import (
    Database,
    DbIdentityRepository,
    IdentityModel,
)

TEST_DATABASE_URL_VARIABLE = "PORTFOLIO_RAG_TEST_DATABASE_URL"


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_database_probe_logs_failure_and_recovery_transitions(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Verify that consecutive failed probes share one warning per outage.

    Args:
        caplog:
            Fixture used to capture probe events.
    """
    caplog.set_level("INFO", logger="portfolio_rag.infrastructure.db.database")
    connection = MagicMock()
    connection.__aenter__.return_value.execute = AsyncMock()
    database = Database(
        "postgresql+asyncpg://test:test@localhost/test", connection_timeout_seconds=1.0
    )

    try:
        with patch.object(
            AsyncEngine,
            "connect",
            side_effect=[TimeoutError(), TimeoutError(), connection, connection],
        ):
            assert not await database.is_ready()
            assert not await database.is_ready()
            assert await database.is_ready()
            assert await database.is_ready()
    finally:
        await database.dispose()

    assert [getattr(record, "event", None) for record in caplog.records] == [
        "dependency_unavailable",
        "database_readiness_recovered",
    ]


@pytest.mark.integration
@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_migrated_database_is_ready_and_has_pgvector() -> None:
    """Verify readiness, pgvector installation, and stable identity upserts."""
    database_url = os.getenv(TEST_DATABASE_URL_VARIABLE)
    if database_url is None:
        pytest.skip(f"{TEST_DATABASE_URL_VARIABLE} is not configured")

    database = Database(database_url, connection_timeout_seconds=2.0)
    try:
        assert await database.is_ready()
        async with database.sessions() as session:
            extension = await session.scalar(
                text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
            )
        assert extension == "vector"

        resolver = ResolveIdentityService(DbIdentityRepository(database.sessions))
        subject = f"integration-{uuid4()}"
        first = await resolver.execute(
            AuthenticatedPrincipal(
                external_subject=subject,
                email="first@example.com",
            )
        )
        second = await resolver.execute(
            AuthenticatedPrincipal(
                external_subject=subject,
                email="updated@example.com",
            )
        )
        assert second.id == first.id
        assert second.email == "updated@example.com"

        async with database.sessions() as session:
            stored_identity = (
                await session.execute(
                    select(IdentityModel).where(
                        IdentityModel.external_subject == subject
                    )
                )
            ).scalar_one()
            assert stored_identity.id == first.id
            assert stored_identity.email == "updated@example.com"
    finally:
        await database.dispose()
