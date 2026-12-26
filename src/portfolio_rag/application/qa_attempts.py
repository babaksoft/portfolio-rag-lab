"""Contracts for recording anonymous live question-and-answer attempts."""

from typing import Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from portfolio_rag.application.answers import AnswerExecution


class QaAttempt(BaseModel):
    """Snapshot of a classified live answer execution.

    Attributes:
        id:
            Application-generated UUID for the attempt and its ranked hits.
        question:
            Original validated question, retained with the attempt.
        correlation_id:
            Request correlation identifier, if available.
        trace_id:
            Lowercase hexadecimal OpenTelemetry trace identifier, if available.
        execution:
            Classified execution and its available evidence, proposal, and metadata.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: UUID = Field(description="Application-generated attempt UUID.")
    question: str = Field(max_length=2048, description="Original validated question.")
    correlation_id: str | None = Field(
        max_length=64, description="Request correlation identifier, or null."
    )
    trace_id: str | None = Field(
        pattern=r"^[0-9a-f]{32}$", description="Hexadecimal trace identifier, or null."
    )
    execution: AnswerExecution = Field(
        description="Snapshot of the classified execution."
    )


class QaAttemptRepository(Protocol):
    """Store an attempt together with every captured ranked hit."""

    async def save(self, attempt: QaAttempt) -> None:
        """Commit one attempt and its hits atomically.

        Args:
            attempt:
                Anonymous question and execution to persist.
        """
        ...
