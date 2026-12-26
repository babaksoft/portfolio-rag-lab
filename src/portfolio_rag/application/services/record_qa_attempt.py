"""Record a classified live answer execution for diagnostics."""

from uuid import uuid4

from portfolio_rag.application.answers import AnswerExecution
from portfolio_rag.application.qa_attempts import QaAttempt, QaAttemptRepository


class RecordQaAttemptService:
    """Assign an attempt ID and persist the captured live execution."""

    def __init__(self, repository: QaAttemptRepository) -> None:
        """Bind the attempt writer.

        Args:
            repository:
                Atomic storage for attempts and their ranked hits.
        """
        self._repository: QaAttemptRepository = repository

    async def execute(
        self,
        question: str,
        execution: AnswerExecution,
        *,
        correlation_id: str | None,
        trace_id: str | None,
    ) -> None:
        """Save anonymously with the available request identifiers.

        Args:
            question:
                Original validated user question.
            execution:
                Snapshot of a classified answer execution.
            correlation_id:
                Request correlation identifier, if available.
            trace_id:
                Hexadecimal trace identifier, if available.
        """
        await self._repository.save(
            QaAttempt(
                id=uuid4(),
                question=question,
                execution=execution,
                correlation_id=correlation_id,
                trace_id=trace_id,
            )
        )
