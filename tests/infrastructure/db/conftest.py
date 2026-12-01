"""Configure PostgreSQL integration tests with an opt-in database URL."""

import os

import pytest
from dotenv import dotenv_values

_TEST_DATABASE_URL = "PORTFOLIO_RAG_TEST_DATABASE_URL"


@pytest.fixture(scope="session")
def integration_database_url(pytestconfig: pytest.Config) -> str:
    """Resolve the integration database URL, preferring the checkout's dotenv file.

    Args:
        pytestconfig:
            Pytest configuration containing the repository root.

    Returns:
        The configured URL for the migrated test database.

    Raises:
        pytest.skip.Exception:
            The test database URL is absent or blank in both configuration sources.
    """
    dotenv_url = dotenv_values(pytestconfig.rootpath / ".env").get(_TEST_DATABASE_URL)
    database_url = (dotenv_url or "").strip() or os.getenv(
        _TEST_DATABASE_URL, ""
    ).strip()
    if not database_url:
        pytest.skip(f"{_TEST_DATABASE_URL} is not configured")
    return database_url
