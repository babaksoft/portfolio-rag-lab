"""Atomically write anonymous diagnostics and prune expired attempts."""

from datetime import timedelta

from sqlalchemy import delete, func
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from portfolio_rag.application import QaAttempt
from portfolio_rag.infrastructure.db.models import QaAttemptModel, QaRetrievalHitModel


class DbQaAttemptRepository:
    """Store snapshots independently of the current retrieval index."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        """Bind the session factory.

        Args:
            sessions:
                Factory for PostgreSQL transactions.
        """
        self._sessions: async_sessionmaker[AsyncSession] = sessions

    async def save(self, attempt: QaAttempt) -> None:
        """Insert the attempt and hit snapshots in one transaction.

        Args:
            attempt:
                Anonymous question and its captured live execution.
        """
        execution = attempt.execution
        result = execution.result
        proposal = execution.proposal
        metadata = execution.model_dump(
            mode="json",
            exclude={"ranked_evidence", "sent_evidence", "proposal", "result"},
        )
        metadata["index_id"] = execution.index.index_id if execution.index else None
        metadata["retrieval_completed"] = execution.ranked_evidence is not None
        sent_count = (
            len(execution.sent_evidence)
            if execution.sent_evidence is not None
            else None
        )
        metadata["sent_count"] = sent_count

        async with self._sessions() as session:
            session.add(
                QaAttemptModel(
                    id=attempt.id,
                    question=attempt.question,
                    correlation_id=attempt.correlation_id,
                    trace_id=attempt.trace_id,
                    outcome=result.status if result is not None else "failed",
                    answer=result.answer if result is not None else None,
                    citation_ranks=(
                        [citation.chunk_id for citation in result.citations]
                        if result is not None
                        else []
                    ),
                    proposal=proposal.model_dump(mode="json") if proposal else None,
                    execution=metadata,
                )
            )
            await session.flush()
            session.add_all(
                QaRetrievalHitModel(
                    attempt_id=attempt.id,
                    rank=rank,
                    **hit.chunk.model_dump(),
                    distance=hit.distance,
                    fusion_score=hit.fusion_score,
                    submitted=rank <= sent_count if sent_count is not None else None,
                )
                for rank, hit in enumerate(execution.ranked_evidence or (), start=1)
            )
            await session.commit()

    async def purge_expired(self) -> None:
        """Delete attempts at least 30 days old and cascade to their hits."""
        async with self._sessions() as session:
            await session.execute(
                delete(QaAttemptModel).where(
                    QaAttemptModel.created_at <= func.now() - timedelta(days=30)
                )
            )
            await session.commit()
