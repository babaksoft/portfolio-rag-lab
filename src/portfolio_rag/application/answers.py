"""Contracts for generating and serving evidence-backed answers."""

from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from portfolio_rag.application.retrieval import EvidenceChunk

AnswerStatus = Literal["answered", "abstained"]
AnswerErrorCode = Literal[
    "index_unavailable", "provider_unavailable", "provider_timeout", "invalid_answer"
]


class AnswerError(Exception):
    """A message failure classified for safe translation at the HTTP boundary.

    Attributes:
        code:
            Stable failure category without provider diagnostics.
    """

    def __init__(self, code: AnswerErrorCode) -> None:
        """Bind the safe category to the failure.

        Args:
            code:
                Stable failure category without provider diagnostics.
        """
        super().__init__(code)
        self.code: AnswerErrorCode = code


class ProposedClaim(BaseModel):
    """One generated answer passage and its proposed supporting excerpts.

    Attributes:
        text:
            Candidate passage in plain prose.
        chunk_ids:
            Request-local IDs of excerpts that support the passage.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    text: str = Field(description="Candidate answer passage in plain prose.")
    chunk_ids: tuple[int, ...] = Field(description="IDs of supporting excerpts.")


class ProposedAnswer(BaseModel):
    """Structured provider response before citation resolution.

    Attributes:
        status:
            Whether the selected evidence supports an answer.
        claims:
            Candidate answer passages. Empty for an abstention.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    status: AnswerStatus = Field(description="Whether the evidence supports an answer.")
    claims: tuple[ProposedClaim, ...] = Field(
        description="Ordered cited passages, or an empty list for abstention."
    )


class GeneratedAnswer(BaseModel):
    """A provider proposal and the number of excerpts it received.

    Attributes:
        proposal:
            Structured provider response.
        excerpt_count:
            Number of excerpts sent, starting at rank one.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    proposal: ProposedAnswer = Field(description="Structured provider response.")
    excerpt_count: int = Field(ge=0, description="Length of the evidence prefix sent.")


class AnswerGenerator(Protocol):
    """Generate an answer using a bounded prefix of the supplied evidence."""

    async def generate(
        self, question: str, excerpts: tuple[str, ...]
    ) -> GeneratedAnswer:
        """Submit one question and ranked excerpts to the generator.

        Args:
            question:
                User's current question.
            excerpts:
                Candidate evidence in rank order, with one-based request-local IDs.

        Returns:
            Proposal and the number of leading excerpts used.
        """
        ...


class AnswerCitation(EvidenceChunk):
    """Resolved citation to a versioned excerpt in the active index.

    Attributes:
        chunk_id:
            Request-local ID shown next to the supported passage.
        corpus_version:
            SHA-256 hash identifying the indexed corpus manifest.
    """

    chunk_id: int = Field(ge=1, description="Request-local ID of the cited excerpt.")
    corpus_version: str = Field(
        description="SHA-256 hash of the indexed corpus manifest."
    )


class AnswerMessageResult(BaseModel):
    """A user-facing message with resolved citations.

    Attributes:
        status:
            Whether the assistant answered or abstained.
        answer:
            Display text with server-generated citation markers for answered passages.
        citations:
            Resolved excerpts referenced by the answer, empty for an abstention.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    status: AnswerStatus = Field(
        description="Whether the assistant answered or abstained."
    )
    answer: str = Field(description="Display text with inline citation markers.")
    citations: tuple[AnswerCitation, ...] = Field(
        description="Resolved evidence citations."
    )
