"""Test database URL selection and authentication settings validation."""

import pytest
from pydantic import SecretStr, ValidationError

from portfolio_rag.api import ApiSettings
from portfolio_rag.composition import resolve_database_url


def test_retrieval_strategy_is_validated_at_startup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve the vector baseline and reject unsupported ranking strategies.

    Args:
        monkeypatch:
            Fixture that restores the process environment.
    """
    monkeypatch.setenv("PORTFOLIO_RAG_API_RETRIEVAL_STRATEGY", "vector")
    assert ApiSettings().retrieval_configuration.model_dump() == {
        "strategy": "vector",
        "top_k": 5,
        "hybrid": None,
    }

    monkeypatch.setenv("PORTFOLIO_RAG_API_RETRIEVAL_STRATEGY", "unknown")
    with pytest.raises(ValidationError, match="retrieval_strategy"):
        ApiSettings()


def test_hybrid_settings_are_configurable_at_startup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve hybrid parameters and reject out-of-range values at startup.

    Args:
        monkeypatch:
            Fixture that restores the process environment.
    """
    monkeypatch.setenv("PORTFOLIO_RAG_API_RETRIEVAL_STRATEGY", "hybrid")
    monkeypatch.setenv("PORTFOLIO_RAG_API_RETRIEVAL_LEXICAL_WEIGHT", "0.75")
    monkeypatch.setenv("PORTFOLIO_RAG_API_RETRIEVAL_CANDIDATE_DEPTH", "20")
    hybrid = ApiSettings().retrieval_configuration.hybrid
    assert hybrid is not None
    assert hybrid.lexical_weight == 0.75
    assert hybrid.candidate_depth == 20

    monkeypatch.setenv("PORTFOLIO_RAG_API_RETRIEVAL_LEXICAL_WEIGHT", "1")
    with pytest.raises(ValidationError, match="retrieval_lexical_weight"):
        ApiSettings()


def test_database_url_override_takes_precedence() -> None:
    """Verify that a complete database URL overrides component settings."""
    settings = ApiSettings(
        database_url=SecretStr("postgresql+asyncpg://override:secret@db/example"),
        database_host="ignored",
    )

    assert (
        resolve_database_url(settings)
        == "postgresql+asyncpg://override:secret@db/example"
    )


def test_database_components_are_safely_encoded() -> None:
    """Encode the component credentials when a complete URL is absent."""
    settings = ApiSettings(
        database_url=None,
        database_host="database.internal",
        database_port=5433,
        database_name="portfolio_rag",
        database_username="portfolio_admin",
        database_password=SecretStr("p@ss/word"),
    )

    assert resolve_database_url(settings) == (
        "postgresql+asyncpg://portfolio_admin:p%40ss%2Fword@"
        "database.internal:5433/portfolio_rag"
    )


def test_production_authentication_requires_every_trust_anchor() -> None:
    """Verify that ALB authentication rejects settings without a load balancer ARN."""
    with pytest.raises(ValidationError, match="alb_arn"):
        ApiSettings(authentication_mode="alb_cognito")
