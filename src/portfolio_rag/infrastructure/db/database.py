"""Asynchronous SQLAlchemy database lifecycle."""

import asyncio
import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

logger = logging.getLogger(__name__)


class Database:
    """Own the backend connection pool and transaction factory.

    Attributes:
        sessions:
            Factory for explicit asynchronous transaction scopes.
    """

    sessions: async_sessionmaker[AsyncSession]
    _was_unavailable: bool

    def __init__(
        self,
        url: str,
        *,
        connection_timeout_seconds: float,
    ) -> None:
        """Configure a lazy asynchronous database connection pool.

        Args:
            url:
                SQLAlchemy asynchronous PostgreSQL connection URL.
            connection_timeout_seconds:
                Maximum duration for connection and readiness attempts.
        """
        self._connection_timeout_seconds = connection_timeout_seconds
        self._was_unavailable = False
        self._engine: AsyncEngine = create_async_engine(
            url,
            pool_pre_ping=True,
            pool_timeout=connection_timeout_seconds,
            connect_args={"timeout": connection_timeout_seconds},
        )
        self.sessions = async_sessionmaker(
            self._engine,
            autoflush=False,
            expire_on_commit=False,
        )

    async def is_ready(self) -> bool:
        """Return whether PostgreSQL accepts a bounded probe query.

        Returns:
            True if the probe finishes within the timeout and succeeds.
        """
        try:
            async with asyncio.timeout(self._connection_timeout_seconds):
                async with self._engine.connect() as connection:
                    await connection.execute(text("SELECT 1"))
        except Exception:  # Readiness must safely collapse adapter failures.
            if not self._was_unavailable:
                self._was_unavailable = True
                logger.warning(
                    "Database readiness failed",
                    extra={
                        "event": "dependency_unavailable",
                        "error_code": "database_unavailable",
                        "outcome": "failure",
                    },
                )
            return False

        if self._was_unavailable:
            self._was_unavailable = False
            logger.info(
                "Database readiness recovered",
                extra={"event": "database_readiness_recovered", "outcome": "success"},
            )
        return True

    async def dispose(self) -> None:
        """Close all pooled database connections during process shutdown."""
        await self._engine.dispose()
