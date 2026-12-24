"""Publish complete builds and rank evidence with pgvector and full-text search."""

import re
from datetime import datetime

from sqlalchemy import Float, String, func, insert, literal_column, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from portfolio_rag.application import EvidenceChunk, IndexSpecification, RankedEvidence
from portfolio_rag.infrastructure.db.models import (
    ActiveRetrievalIndexModel,
    EvidenceChunkModel,
    RetrievalIndexModel,
)

_ACTIVE_SLOT = 1
_LEXICAL_TERM = re.compile(r"[\w]+(?:[./-][\w]+)*")


class DbRetrievalRepository:
    """Persist immutable retrieval builds with a transactional active pointer."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        """Bind the database transaction factory.

        Args:
            sessions:
                Factory for asynchronous PostgreSQL sessions.
        """
        self._sessions: async_sessionmaker[AsyncSession] = sessions

    async def find_index(self, index_id: str | None) -> IndexSpecification | None:
        """Resolve a candidate or the active build in one statement.

        Args:
            index_id:
                Build ID, or None for the active pointer.

        Returns:
            The published specification, if present.
        """
        statement = select(RetrievalIndexModel.specification)
        if index_id is None:
            statement = statement.join(
                ActiveRetrievalIndexModel,
                RetrievalIndexModel.index_id == ActiveRetrievalIndexModel.index_id,
            ).where(ActiveRetrievalIndexModel.slot == _ACTIVE_SLOT)
        else:
            statement = statement.where(RetrievalIndexModel.index_id == index_id)
        async with self._sessions() as session:
            specification = await session.scalar(statement)
        return (
            None
            if specification is None
            else IndexSpecification.model_validate(specification)
        )

    async def save(
        self,
        index: IndexSpecification,
        chunks: list[EvidenceChunk],
        vectors: list[list[float]],
    ) -> None:
        """Insert the build and its chunks atomically, with one winner per ID.

        Args:
            index:
                Specification of the complete build.
            chunks:
                Excerpts in the same order as the vectors.
            vectors:
                Validated document embeddings.
        """
        statement = (
            pg_insert(RetrievalIndexModel)
            .values(index_id=index.index_id, specification=index.model_dump())
            .on_conflict_do_nothing(index_elements=[RetrievalIndexModel.index_id])
            .returning(RetrievalIndexModel.index_id)
        )
        async with self._sessions.begin() as session:
            if await session.scalar(statement) is not None:
                await session.execute(
                    insert(EvidenceChunkModel),
                    [
                        {
                            **chunk.model_dump(),
                            "index_id": index.index_id,
                            "embedding": vector,
                        }
                        for chunk, vector in zip(chunks, vectors, strict=True)
                    ],
                )

    async def activate(self, index_id: str) -> datetime:
        """Switch the active pointer in one transaction.

        Args:
            index_id:
                Identifier of a complete build.

        Returns:
            Database time of activation.

        Raises:
            ValueError:
                The requested build does not exist.
        """
        statement = (
            pg_insert(ActiveRetrievalIndexModel)
            .values(
                slot=_ACTIVE_SLOT,
                index_id=index_id,
                activated_at=func.clock_timestamp(),
            )
            .on_conflict_do_update(
                index_elements=[ActiveRetrievalIndexModel.slot],
                set_={"index_id": index_id, "activated_at": func.clock_timestamp()},
            )
            .returning(ActiveRetrievalIndexModel.activated_at)
        )
        async with self._sessions.begin() as session:
            if await session.get(RetrievalIndexModel, index_id) is None:
                raise ValueError("Requested retrieval index is unavailable")
            return (await session.execute(statement)).scalar_one()

    async def rank(
        self, index_id: str, vector: list[float], top_k: int
    ) -> tuple[RankedEvidence, ...]:
        """Perform an exact cosine search with a stable source and line tie-break.

        Args:
            index_id:
                Complete build to query.
            vector:
                Query embedding in that build's embedding space.
            top_k:
                Maximum number of evidence rows.

        Returns:
            Excerpts and cosine distances in rank order.
        """
        chunk = EvidenceChunkModel
        distance = chunk.embedding.op("<=>", return_type=Float())(vector)
        statement = (
            select(
                chunk.source_id,
                chunk.origin_url,
                chunk.start_line,
                chunk.end_line,
                chunk.text,
                distance,
            )
            .where(chunk.index_id == index_id)
            .order_by(distance, chunk.source_id.collate("C"), chunk.start_line)
            .limit(top_k)
        )
        async with self._sessions() as session:
            rows = await session.execute(statement)
            return tuple(
                RankedEvidence(
                    chunk=EvidenceChunk(
                        source_id=source_id,
                        origin_url=origin_url,
                        start_line=start_line,
                        end_line=end_line,
                        text=text,
                    ),
                    distance=score,
                )
                for source_id, origin_url, start_line, end_line, text, score in rows
            )

    async def rank_lexical(
        self, index_id: str, query: str, top_k: int
    ) -> tuple[EvidenceChunk, ...]:
        """Rank excerpts matching any searchable term in the original question.

        Args:
            index_id:
                Complete build to query.
            query:
                Original question, tokenized into disjunctive search terms.
            top_k:
                Maximum number of matching evidence rows.

        Returns:
            Matching excerpts ordered by PostgreSQL lexical rank and stable ties.
        """
        terms = _LEXICAL_TERM.findall(query)
        if not terms:
            return ()

        search_configuration = literal_column("'english'::regconfig", String())
        # Quote each token so question text cannot supply web search operators.
        query_text = " OR ".join(f'"{term}"' for term in dict.fromkeys(terms))
        lexical_query = func.websearch_to_tsquery(search_configuration, query_text)
        chunk = EvidenceChunkModel
        document = func.to_tsvector(search_configuration, chunk.text)
        score = func.ts_rank(document, lexical_query)
        statement = (
            select(
                chunk.source_id,
                chunk.origin_url,
                chunk.start_line,
                chunk.end_line,
                chunk.text,
            )
            .where(chunk.index_id == index_id, document.bool_op("@@")(lexical_query))
            .order_by(score.desc(), chunk.source_id.collate("C"), chunk.start_line)
            .limit(top_k)
        )
        async with self._sessions() as session:
            rows = await session.execute(statement)
            return tuple(
                EvidenceChunk(
                    source_id=source_id,
                    origin_url=origin_url,
                    start_line=start_line,
                    end_line=end_line,
                    text=text,
                )
                for source_id, origin_url, start_line, end_line, text in rows
            )
