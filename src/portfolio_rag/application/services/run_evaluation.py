"""Execute benchmark questions through the normal answer service."""

from collections.abc import AsyncIterator, Mapping

from portfolio_rag.application.answers import AnswerError, AnswerExecution
from portfolio_rag.application.services.answer_message import AnswerMessageService


class RunEvaluationService:
    """Stream ordered executions against one explicitly selected index."""

    def __init__(self, answer_service: AnswerMessageService) -> None:
        """Bind the normal answer path.

        Args:
            answer_service:
                Use case that executes and captures a single answer.
        """
        self._answer_service: AnswerMessageService = answer_service

    async def execute(
        self, questions: Mapping[str, str], *, index_id: str
    ) -> AsyncIterator[tuple[str, AnswerExecution]]:
        """Run questions serially, retaining every expected execution failure.

        Args:
            questions:
                Ordered mapping from case IDs to question text.
            index_id:
                Validated index to use for the entire run.

        Yields:
            Each case ID and its execution record.

        Raises:
            RuntimeError:
                The answer service did not capture exactly one execution.
        """
        for case_id, question in questions.items():
            captures: list[AnswerExecution] = []
            try:
                await self._answer_service.execute(
                    question, index_id=index_id, capture=captures.append
                )
            except AnswerError:
                # The answer service captures the classified error before raising.
                pass
            if len(captures) != 1:
                raise RuntimeError("Expected one answer execution per case")
            yield case_id, captures[0]
