"""Construct and manage the API runtime dependencies."""

import asyncio
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress
from functools import partial

import httpx
from fastapi import FastAPI
from openai import AsyncOpenAI
from opentelemetry.sdk.trace import TracerProvider
from pydantic import ValidationError
from pydantic_settings import SettingsError

from portfolio_rag import configure_structured_logging
from portfolio_rag.api import ApiSettings, ReadinessProbe, build_app
from portfolio_rag.application import IdentityResolver, IdentityVerifier
from portfolio_rag.application.services import (
    AnswerMessageService,
    RecordQaAttemptService,
    ResolveIdentityService,
    RetrieveEvidenceService,
)
from portfolio_rag.composition.database_url import resolve_database_url
from portfolio_rag.infrastructure.auth import AlbCognitoIdentityVerifier
from portfolio_rag.infrastructure.db import (
    Database,
    DbIdentityRepository,
    DbQaAttemptRepository,
    DbRetrievalRepository,
)
from portfolio_rag.infrastructure.providers.answers import OpenAIAnswerGenerator
from portfolio_rag.infrastructure.providers.embeddings import OpenAIEmbedder
from portfolio_rag.infrastructure.telemetry import TraceSettings, create_trace_provider

logger = logging.getLogger(__name__)


async def _purge_expired_attempts(repository: DbQaAttemptRepository) -> None:
    """Apply retention at startup and hourly while the API is running.

    Args:
        repository:
            Diagnostics adapter that deletes expired attempts and their hits.
    """
    while True:
        try:
            async with asyncio.timeout(5):
                await repository.purge_expired()
        except Exception:
            logger.warning(
                "Q&A diagnostics retention cleanup failed",
                extra={"event": "qa_retention_failed", "outcome": "failure"},
            )
        await asyncio.sleep(3600)


@asynccontextmanager
async def _lifespan(
    application: FastAPI,
    *,
    database: Database | None,
    openai: AsyncOpenAI | None,
    trace_provider: TracerProvider | None,
    qa_repository: DbQaAttemptRepository | None,
) -> AsyncGenerator[None, None]:
    """Release process-owned provider and database connections on shutdown.

    Args:
        application:
            FastAPI instance passed by the lifespan hook.
        database:
            Process-owned database to dispose, if one was created.
        openai:
            Process-owned provider client, if configured.
        trace_provider:
            Trace provider to flush and release at shutdown, if configured.
        qa_repository:
            Diagnostics repository for periodic retention cleanup, if configured.

    Yields:
        Control to FastAPI until shutdown.
    """
    retention_task = (
        asyncio.create_task(_purge_expired_attempts(qa_repository))
        if qa_repository is not None
        else None
    )
    try:
        yield
    finally:
        if retention_task is not None:
            retention_task.cancel()
            with suppress(asyncio.CancelledError):
                await retention_task
        try:
            if openai is not None:
                await openai.close()
        finally:
            try:
                if database is not None:
                    await database.dispose()
            finally:
                if trace_provider is not None:
                    await asyncio.to_thread(trace_provider.shutdown)


def create_app(
    settings: ApiSettings | None = None,
    readiness_probe: ReadinessProbe | None = None,
    identity_verifier: IdentityVerifier | None = None,
    identity_resolver: IdentityResolver | None = None,
    answer_message_service: AnswerMessageService | None = None,
    record_qa_attempt_service: RecordQaAttemptService | None = None,
) -> FastAPI:
    """Create the API application with its process-level dependencies.

    Args:
        settings:
            Optional settings override used by tests and alternate runtimes.
        readiness_probe:
            Optional required-dependency probe used by boundary tests.
        identity_verifier:
            Optional credential verifier used by authentication boundary tests.
        identity_resolver:
            Optional internal identity resolver used by boundary tests.
        answer_message_service:
            Optional message use case for boundary tests.
        record_qa_attempt_service:
            Optional diagnostics writer override for boundary tests.

    Returns:
        Configured FastAPI application.

    Raises:
        ValueError:
            API settings are invalid or production authentication uses a custom
            probe without an identity resolver.
    """
    try:
        api_settings = settings or ApiSettings()
        trace_settings = TraceSettings()
    except (SettingsError, ValidationError):
        configure_structured_logging(service="portfolio-rag-api")
        logger.error(
            "API configuration is invalid",
            extra={"event": "configuration_invalid", "outcome": "failure"},
        )
        raise ValueError("API configuration is invalid.") from None

    configure_structured_logging(
        service=api_settings.service_name,
        level=api_settings.log_level,
    )
    database = None
    if readiness_probe is None:
        database = Database(
            resolve_database_url(api_settings),
            connection_timeout_seconds=(
                api_settings.database_connection_timeout_seconds
            ),
        )
        readiness_probe = database

    if api_settings.authentication_mode == "alb_cognito":
        if identity_verifier is None:
            assert api_settings.alb_arn is not None
            assert api_settings.cognito_user_pool_id is not None
            assert api_settings.cognito_client_id is not None
            identity_verifier = AlbCognitoIdentityVerifier(
                region=api_settings.aws_region,
                load_balancer_arn=api_settings.alb_arn,
                user_pool_id=api_settings.cognito_user_pool_id,
                client_id=api_settings.cognito_client_id,
                required_group=api_settings.authorized_group,
            )
        if identity_resolver is None:
            if database is None:
                raise ValueError(
                    "identity_resolver is required when a readiness probe replaces "
                    "the production database"
                )
            identity_resolver = ResolveIdentityService(
                DbIdentityRepository(database.sessions)
            )

    openai = None
    key = api_settings.openai_api_key
    if (
        answer_message_service is None
        and database is not None
        and key
        and key.get_secret_value().strip()
    ):
        transport = httpx.AsyncClient(follow_redirects=False)
        openai = AsyncOpenAI(
            api_key=key.get_secret_value(), http_client=transport, max_retries=0
        )
        answer_message_service = AnswerMessageService(
            RetrieveEvidenceService(
                DbRetrievalRepository(database.sessions),
                OpenAIEmbedder(
                    key,
                    query_client=openai,
                    timeout_seconds=5.0,
                    async_http_client=transport,
                ),
                configuration=api_settings.retrieval_configuration,
            ),
            OpenAIAnswerGenerator(openai),
        )

    qa_repository = None
    if database is not None:
        qa_repository = DbQaAttemptRepository(database.sessions)
        if record_qa_attempt_service is None:
            record_qa_attempt_service = RecordQaAttemptService(qa_repository)

    trace_provider = None
    if trace_settings.trace_endpoint is not None:
        trace_provider = create_trace_provider(
            str(trace_settings.trace_endpoint),
            api_settings.service_name,
            shutdown_on_exit=False,
        )

    return build_app(
        settings=api_settings,
        answer_message_service=answer_message_service,
        record_qa_attempt_service=record_qa_attempt_service,
        readiness_probe=readiness_probe,
        identity_verifier=identity_verifier,
        identity_resolver=identity_resolver,
        lifespan=partial(
            _lifespan,
            database=database,
            openai=openai,
            trace_provider=trace_provider,
            qa_repository=qa_repository,
        ),
        tracer=trace_provider.get_tracer(__name__)
        if trace_provider is not None
        else None,
    )
