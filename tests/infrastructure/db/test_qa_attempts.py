"""Verify live attempt persistence and retention against migrated PostgreSQL."""

from datetime import timedelta
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import httpx
import pytest
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import ALWAYS_OFF
from pydantic import SecretStr
from sqlalchemy import func, select, update

from portfolio_rag.api import ApiSettings
from portfolio_rag.application import (
    DEFAULT_HYBRID_RETRIEVAL_CONFIGURATION,
    EvidenceChunk,
    GeneratedAnswer,
    GenerationAttempt,
    IndexSpecification,
    ProposedAnswer,
    ProposedClaim,
    RankedEvidence,
    RetrievalConfiguration,
    RetrievalResult,
)
from portfolio_rag.application.services import AnswerMessageService
from portfolio_rag.composition import create_app
from portfolio_rag.infrastructure.db import (
    Database,
    DbQaAttemptRepository,
    QaAttemptModel,
    QaRetrievalHitModel,
)


def _proposal(*ranks: int) -> GeneratedAnswer:
    """Build a parsed model proposal using one submitted excerpt.

    Args:
        ranks:
            Proposed citation ranks, empty to simulate an abstention.

    Returns:
        Proposal and generation metadata.
    """
    return GeneratedAnswer(
        proposal=ProposedAnswer(
            status="answered" if ranks else "abstained",
            claims=(ProposedClaim(text="Fixture answer", chunk_ids=ranks),)
            if ranks
            else (),
        ),
        attempt=GenerationAttempt(
            excerpt_count=1, requested_model="test/answer", input_tokens=27
        ),
    )


@pytest.mark.integration
@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_live_attempt_snapshots_and_retention(
    integration_database_url: str,
) -> None:
    """Keep ordered evidence and rejected proposals, roll back failures, and expire hits.

    Args:
        integration_database_url:
            URL of the disposable migrated PostgreSQL database.
    """
    index = IndexSpecification(
        corpus_version="a" * 64, chunking_revision="test", embedding_model="fake"
    )
    configuration = RetrievalConfiguration(
        strategy="hybrid", hybrid=DEFAULT_HYBRID_RETRIEVAL_CONFIGURATION
    )
    excerpt = EvidenceChunk(
        source_id="portfolio",
        origin_url="https://example.com/commit",
        start_line=2,
        end_line=3,
        text="First ranked excerpt",
    )
    evidence = (
        RankedEvidence(chunk=excerpt, distance=0.1, fusion_score=0.015),
        RankedEvidence(
            chunk=excerpt.model_copy(update={"text": "Second ranked excerpt"}),
            distance=None,
            fusion_score=0.012,
        ),
    )
    invalid_hit = evidence[0].model_copy(
        update={"chunk": excerpt.model_copy(update={"end_line": 1})}
    )
    retrieval = Mock(
        configuration=configuration,
        execute=AsyncMock(
            side_effect=[
                RetrievalResult(index=index, evidence=evidence),
                RetrievalResult(index=index, evidence=evidence),
                RetrievalResult(index=index, evidence=evidence),
                RetrievalResult(index=index, evidence=(invalid_hit,)),
            ]
        ),
    )
    generator = Mock(
        generate=AsyncMock(
            side_effect=[
                _proposal(1),
                _proposal(),
                _proposal(2),
                _proposal(1),
            ]
        )
    )
    app = create_app(
        settings=ApiSettings(  # type: ignore[call-arg]
            _env_file=None,
            authentication_mode="disabled",
            database_url=SecretStr(integration_database_url),
        ),
        answer_message_service=AnswerMessageService(retrieval, generator),
    )
    database = Database(integration_database_url, connection_timeout_seconds=2.0)
    tracer_provider = TracerProvider(sampler=ALWAYS_OFF)
    app.state.tracer = tracer_provider.get_tracer(__name__)
    trace_id = uuid4().hex
    cases = ("answered", "abstained", "rejected", "write-failed")
    correlation_ids = {case: str(uuid4()) for case in cases}
    try:
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://testserver"
            ) as client,
        ):
            responses = {
                case: await client.post(
                    "/v1/messages",
                    json={"message": case},
                    headers={
                        "X-Correlation-ID": correlation_ids[case],
                        "traceparent": f"00-{trace_id}-1234567890abcdef-00",
                    },
                )
                for case in cases
            }

        assert [response.status_code for response in responses.values()] == [
            200,
            200,
            502,
            200,
        ]
        assert responses["rejected"].json()["code"] == "invalid_answer"
        async with database.sessions.begin() as session:
            attempts = {
                attempt.question: attempt
                for attempt in await session.scalars(
                    select(QaAttemptModel).where(
                        QaAttemptModel.correlation_id.in_(correlation_ids.values())
                    )
                )
            }
            assert attempts.keys() == {"answered", "abstained", "rejected"}
            answered = attempts["answered"]
            assert answered.outcome == "answered"
            assert answered.trace_id == trace_id
            assert (
                answered.correlation_id
                == responses["answered"].json()["correlation_id"]
            )
            assert answered.answer == responses["answered"].json()["answer"]
            assert answered.citation_ranks == [1]
            assert answered.execution["index_id"] == index.index_id
            assert (
                answered.execution["retrieval_configuration"]
                == configuration.model_dump()
            )
            assert answered.execution["generation"]["input_tokens"] == 27
            assert (
                answered.execution["total_ms"]
                >= answered.execution["retrieval_ms"]
                >= 0
            )
            assert attempts["abstained"].outcome == "abstained"
            assert attempts["abstained"].citation_ranks == []
            assert (
                attempts["abstained"].execution["abstention_reason"]
                == "model_abstained"
            )
            rejected = attempts["rejected"]
            assert rejected.outcome == "failed"
            assert rejected.execution["error_code"] == "invalid_answer"
            assert rejected.answer is None
            assert rejected.citation_ranks == []
            assert rejected.proposal == _proposal(2).proposal.model_dump(mode="json")
            hits = (
                await session.scalars(
                    select(QaRetrievalHitModel)
                    .where(QaRetrievalHitModel.attempt_id == answered.id)
                    .order_by(QaRetrievalHitModel.rank)
                )
            ).all()
            assert [hit.rank for hit in hits] == [1, 2]
            assert [hit.submitted for hit in hits] == [True, False]
            assert [hit.text for hit in hits] == [hit.chunk.text for hit in evidence]
            assert [hit.distance for hit in hits] == [0.1, None]
            assert [hit.fusion_score for hit in hits] == [0.015, 0.012]
            cited = responses["answered"].json()["citations"][0]
            assert (
                cited["chunk_id"],
                cited["source_id"],
                cited["start_line"],
                cited["end_line"],
            ) == (
                hits[0].rank,
                hits[0].source_id,
                hits[0].start_line,
                hits[0].end_line,
            )
            await session.execute(
                update(QaAttemptModel)
                .where(QaAttemptModel.id == answered.id)
                .values(created_at=func.now() - timedelta(days=31))
            )

        await DbQaAttemptRepository(database.sessions).purge_expired()
        async with database.sessions() as session:
            assert await session.get(QaAttemptModel, answered.id) is None
            assert await session.get(QaRetrievalHitModel, (answered.id, 1)) is None
            assert await session.get(QaAttemptModel, rejected.id) is not None
    finally:
        tracer_provider.shutdown()
        await database.dispose()
