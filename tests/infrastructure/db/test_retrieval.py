"""Verify versioned index lifecycle and ranking in migrated PostgreSQL."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from portfolio_rag.application import EMBEDDING_DIMENSIONS
from portfolio_rag.application.services import (
    ActivateRetrievalIndexService,
    BuildRetrievalIndexService,
    RetrieveEvidenceService,
)
from portfolio_rag.infrastructure.corpus import load_corpus
from portfolio_rag.infrastructure.corpus.indexing import (
    CHUNKING_REVISION,
    prepare_chunks,
)
from portfolio_rag.infrastructure.db import Database, DbRetrievalRepository

_TEST_DATABASE_URL = "PORTFOLIO_RAG_TEST_DATABASE_URL"
_SEED = Path(__file__).resolve().parents[3] / "data" / "portfolio" / "seed-v1"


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

    async def embed_query(self, query: str) -> list[float]:
        """Embed the snapshot question used in the test.

        Args:
            query:
                Question passed through the retrieval service.

        Returns:
            Unit vector matching the expected snapshot section.
        """
        return _embedding(1)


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
async def test_build_rank_activate_and_recover() -> None:
    """Verify candidate queries, ties, concurrent reuse, and failed write rollback."""
    database_url = os.getenv(_TEST_DATABASE_URL)
    if database_url is None:
        pytest.skip(f"{_TEST_DATABASE_URL} is not configured")
    corpus = load_corpus(_SEED / "corpus")
    chunks = prepare_chunks(corpus)
    revision = f"{CHUNKING_REVISION}-{uuid4()}"
    embedder = _SeedEmbedder()
    database = Database(database_url, connection_timeout_seconds=2.0)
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
