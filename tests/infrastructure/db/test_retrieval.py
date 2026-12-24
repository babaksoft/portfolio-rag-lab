"""Verify versioned index lifecycle and ranking in migrated PostgreSQL."""

import asyncio
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, Mock, call
from uuid import uuid4

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy.exc import IntegrityError

from portfolio_rag.api import ApiSettings
from portfolio_rag.application import (
    EMBEDDING_DIMENSIONS,
    EvidenceChunk,
    GeneratedAnswer,
    GenerationAttempt,
    HybridRetrievalConfiguration,
    IndexSpecification,
    ProposedAnswer,
    ProposedClaim,
    QueryEmbedding,
    RetrievalConfiguration,
    RetrievalStrategy,
)
from portfolio_rag.application.services import (
    ActivateRetrievalIndexService,
    BuildRetrievalIndexService,
    RetrieveEvidenceService,
)
from portfolio_rag.composition import create_app, run_local_evaluation
from portfolio_rag.infrastructure.corpus import load_corpus, load_evaluation_cases
from portfolio_rag.infrastructure.corpus.indexing import (
    CHUNKING_REVISION,
    prepare_chunks,
)
from portfolio_rag.infrastructure.db import Database, DbRetrievalRepository
from portfolio_rag.infrastructure.evaluation import Pricing, load_saved_run

_ROOT = Path(__file__).resolve().parents[3]
_SEED = _ROOT / "data" / "portfolio" / "seed-v1"


class _SeedEmbedder:
    """Return vectors that rank known fixture sections ahead of tied distractors."""

    model_id = "test/seed"

    def __init__(self) -> None:
        """Track document embedding calls."""
        self.build_calls = 0

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed the fixture's snapshot section in the query direction.

        Args:
            texts:
                Prepared seed excerpts in submission order.

        Returns:
            One deterministic vector per excerpt.
        """
        self.build_calls += 1
        await asyncio.sleep(0)
        return [
            _embedding(1) if "resolve a ref to a commit" in text else _embedding(0)
            for text in texts
        ]

    async def embed_query(self, query: str) -> QueryEmbedding:
        """Embed the snapshot question used in the test.

        Args:
            query:
                Question passed through the retrieval service.

        Returns:
            Query embedding matching the expected snapshot section.
        """
        return QueryEmbedding(vector=_embedding(1))


def _embedding(coordinate: int) -> list[float]:
    """Build one unit vector in the given direction.

    Args:
        coordinate:
            Coordinate to set to one.

    Returns:
        Full-size unit vector aligned with that coordinate.
    """
    vector = [0.0] * EMBEDDING_DIMENSIONS
    vector[coordinate] = 1.0
    return vector


@pytest.mark.integration
@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_build_rank_activate_and_recover(integration_database_url: str) -> None:
    """Verify candidate queries, ties, concurrent reuse, and failed write rollback.

    Args:
        integration_database_url:
            URL of the dedicated migrated integration database.
    """
    corpus = load_corpus(_SEED / "corpus")
    chunks = prepare_chunks(corpus)
    revision = f"{CHUNKING_REVISION}-{uuid4()}"
    embedder = _SeedEmbedder()
    database = Database(integration_database_url, connection_timeout_seconds=2.0)
    repository = DbRetrievalRepository(database.sessions)
    build = BuildRetrievalIndexService(repository, embedder)
    retrieve = RetrieveEvidenceService(repository, embedder)
    activate = ActivateRetrievalIndexService(repository)
    question = "How does GenAI Template read a reproducible source snapshot?"

    try:
        first, duplicate = await asyncio.gather(
            build.execute(corpus.version, revision, chunks),
            build.execute(corpus.version, revision, chunks),
        )
        assert first == duplicate
        before = embedder.build_calls
        assert await build.execute(corpus.version, revision, chunks) == first
        assert embedder.build_calls == before
        complete = await retrieve.execute(question, index_id=first.index_id, top_k=100)
        assert len(complete.evidence) == len(chunks)

        candidate = await retrieve.execute(question, index_id=first.index_id, top_k=3)
        assert candidate.index == first
        assert len(candidate.evidence) == 3
        best = candidate.evidence[0]
        source = next(
            source
            for source in corpus.manifest.sources
            if source.source_id == "genai-template-committed-snapshots"
        )
        assert best.chunk.source_id == "genai-template-committed-snapshots"
        assert best.chunk.origin_url == str(source.origin_url)
        assert best.chunk.start_line <= 13 <= 17 <= best.chunk.end_line
        assert best.distance == pytest.approx(0)
        assert [item.distance for item in candidate.evidence[1:]] == [1.0, 1.0]
        tied_keys = [
            (item.chunk.source_id, item.chunk.start_line)
            for item in candidate.evidence[1:]
        ]
        assert tied_keys == sorted(tied_keys)

        await activate.execute(first.index_id)
        with pytest.raises(IntegrityError):
            await build.execute(corpus.version, f"{revision}-next", [chunks[0]] * 2)
        assert await retrieve.execute(question, top_k=3) == candidate

        second = await build.execute(corpus.version, f"{revision}-next", chunks)
        assert await retrieve.execute(question, top_k=3) == candidate
        await activate.execute(second.index_id)
        assert (await retrieve.execute(question)).index == second
        await activate.execute(first.index_id)
        assert await retrieve.execute(question, top_k=3) == candidate
    finally:
        await database.dispose()


def _generate_fixture_answer(
    question: str, excerpts: tuple[str, ...]
) -> GeneratedAnswer:
    """Provide deterministic cited answers and abstain on the retention question.

    Args:
        question:
            Fixture dataset question.
        excerpts:
            Ranked excerpt text provided to the generator.

    Returns:
        A fixed provider proposal with its excerpt count.
    """
    if "How many days" in question:
        proposal = ProposedAnswer(status="abstained", claims=())
    else:
        proposal = ProposedAnswer(
            status="answered",
            claims=(ProposedClaim(text="Fixture fact", chunk_ids=(1,)),),
        )
    return GeneratedAnswer(
        proposal=proposal,
        attempt=GenerationAttempt(
            excerpt_count=len(excerpts), requested_model="test/answer"
        ),
    )


@pytest.mark.integration
@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
@pytest.mark.parametrize("strategy", ["vector", "hybrid"])
async def test_api_and_benchmark_share_retrieval_configuration(
    integration_database_url: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    strategy: RetrievalStrategy,
) -> None:
    """Compare the active and pinned answer paths against the same build.

    Args:
        integration_database_url:
            URL of the dedicated migrated integration database.
        tmp_path:
            Temporary destination for benchmark files.
        monkeypatch:
            Fixture for replacing the API's external inference providers.
        strategy:
            Retrieval mode to exercise through both entry points.
    """
    corpus_dir = _SEED / "corpus"
    dataset_path = _SEED / "evaluation.json"
    corpus = load_corpus(corpus_dir)
    dataset = load_evaluation_cases(dataset_path, corpus)
    embedder = _SeedEmbedder()
    generator = Mock(generate=AsyncMock(side_effect=_generate_fixture_answer))
    monkeypatch.setattr(
        "portfolio_rag.composition.api.OpenAIEmbedder", Mock(return_value=embedder)
    )
    monkeypatch.setattr(
        "portfolio_rag.composition.api.OpenAIAnswerGenerator",
        Mock(return_value=generator),
    )
    settings = ApiSettings(  # type: ignore[call-arg]
        _env_file=None,
        authentication_mode="disabled",
        database_url=SecretStr(integration_database_url),
        openai_api_key=SecretStr("synthetic-key"),
        retrieval_strategy=strategy,
    )
    pricing = Pricing(
        as_of=date(2026, 12, 9),
        source="Synthetic rates for tests",
        embedding_model=embedder.model_id,
        generation_model="test/answer",
        embedding_input=Decimal(0),
        generation_input=Decimal(0),
        generation_output=Decimal(0),
    )
    database = Database(integration_database_url, connection_timeout_seconds=2.0)
    repository = DbRetrievalRepository(database.sessions)
    output = tmp_path / "run"

    try:
        index = await BuildRetrievalIndexService(repository, embedder).execute(
            corpus.version, f"{CHUNKING_REVISION}-{uuid4()}", prepare_chunks(corpus)
        )
        await ActivateRetrievalIndexService(repository).execute(index.index_id)
        retrieve = RetrieveEvidenceService(
            repository, embedder, configuration=settings.retrieval_configuration
        )
        expected = [
            (await retrieve.execute(case.question, index_id=index.index_id)).evidence
            for case in dataset.cases
        ]
        app = create_app(settings=settings)
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://testserver"
            ) as client,
        ):
            responses = [
                await client.post("/v1/messages", json={"message": case.question})
                for case in dataset.cases
            ]
        assert (
            await run_local_evaluation(
                corpus_dir=corpus_dir,
                dataset_path=dataset_path,
                index_id=index.index_id,
                output_dir=output,
                pricing=pricing,
                repository=repository,
                embedder=embedder,
                generator=generator,
                generation_model="test/answer",
                checkout=_ROOT,
                retrieval_configuration=settings.retrieval_configuration,
            )
            == 0
        )
    finally:
        await database.dispose()

    run = load_saved_run(output)
    assert run.manifest.retrieval == settings.retrieval_configuration
    assert [response.json()["status"] for response in responses] == [
        "answered",
        "answered",
        "abstained",
    ]
    for response, record, evidence in zip(
        responses, run.records, expected, strict=True
    ):
        assert response.status_code == 200
        assert len(evidence) == 5
        assert record.execution.ranked_evidence == evidence
        assert record.execution.sent_evidence == evidence
        assert record.execution.result is not None
        result = response.json()
        del result["correlation_id"]
        assert result == record.execution.result.model_dump(mode="json")
    assert (
        generator.generate.await_args_list
        == [
            call(case.question, tuple(hit.chunk.text for hit in evidence))
            for case, evidence in zip(dataset.cases, expected, strict=True)
        ]
        * 2
    )


def _chunk(source_id: str, text: str) -> EvidenceChunk:
    """Create one single-line excerpt for ranking in an isolated test build.

    Args:
        source_id:
            Identifier used for deterministic ties.
        text:
            Content to index for lexical retrieval.

    Returns:
        One citable test excerpt.
    """
    return EvidenceChunk(
        source_id=source_id,
        text=text,
        start_line=1,
        end_line=1,
        origin_url=f"https://example.com/{source_id}",
    )


@pytest.mark.integration
@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_hybrid_recovers_lexical_only_evidence_with_stable_ties(
    integration_database_url: str,
) -> None:
    """Exercise overlap, weight changes, empty lexical results, and build isolation.

    Args:
        integration_database_url:
            URL of the dedicated migrated integration database.
    """
    database = Database(integration_database_url, connection_timeout_seconds=2.0)
    repository = DbRetrievalRepository(database.sessions)
    embedder = _SeedEmbedder()
    index = IndexSpecification(
        corpus_version="a" * 64,
        chunking_revision=str(uuid4()),
        embedding_model=embedder.model_id,
    )
    other_index = index.model_copy(update={"chunking_revision": str(uuid4())})
    hybrid = HybridRetrievalConfiguration(candidate_depth=5)
    retrieve = RetrieveEvidenceService(
        repository,
        embedder,
        configuration=RetrievalConfiguration(strategy="hybrid", hybrid=hybrid),
    )
    lexical_first = RetrieveEvidenceService(
        repository,
        embedder,
        configuration=RetrievalConfiguration(
            strategy="hybrid",
            hybrid=hybrid.model_copy(update={"lexical_weight": 0.8}),
        ),
    )
    chunks = [_chunk(source_id, "planet") for source_id in ("a", "b", "c", "d")]
    chunks.extend([_chunk("m-overlap", "quasar"), _chunk("z-lexical", "quasar")])

    try:
        await repository.save(
            index, chunks, [_embedding(0)] * 4 + [_embedding(1), _embedding(0)]
        )
        await repository.save(
            other_index, [_chunk("foreign", "quasar")], [_embedding(1)]
        )
        await repository.activate(other_index.index_id)
        question = "Which excerpt mentions QUASAR?"
        paired = await retrieve.execute(question, index_id=index.index_id)
        weighted = await lexical_first.execute(question, index_id=index.index_id)
        vector = await repository.rank(index.index_id, _embedding(1), 5)
        empty = await retrieve.execute("the and or", index_id=index.index_id)
        active = await retrieve.execute(question)
    finally:
        await database.dispose()

    assert [hit.chunk.source_id for hit in vector] == ["m-overlap", "a", "b", "c", "d"]
    assert [hit.chunk.source_id for hit in paired.evidence] == [
        "m-overlap",
        "a",
        "z-lexical",
        "b",
        "c",
    ]
    assert paired.evidence[0].fusion_score == pytest.approx(1 / 61)
    assert paired.evidence[1].fusion_score == paired.evidence[2].fusion_score
    assert paired.evidence[2].distance is None
    assert weighted.evidence[1].chunk.source_id == "z-lexical"
    assert [hit.chunk for hit in empty.evidence] == [hit.chunk for hit in vector]
    assert [hit.chunk.source_id for hit in active.evidence] == ["foreign"]
