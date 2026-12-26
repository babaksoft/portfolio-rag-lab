"""Contracts for generating and serving evidence-backed answers."""

from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from portfolio_rag.application.retrieval import (
    EvidenceChunk,
    IndexSpecification,
    RankedEvidence,
    RetrievalConfiguration,
)

AnswerStatus = Literal["answered", "abstained"]
AnswerErrorCode = Literal[
    "index_unavailable", "provider_unavailable", "provider_timeout", "invalid_answer"
]
AbstentionReason = Literal["no_hits", "no_excerpt_fit", "model_abstained"]


class GenerationAttempt(BaseModel):
    """Request selection and provider usage for the generation step.

    Attributes:
        excerpt_count:
            Number of leading excerpts submitted. Zero means the provider was skipped.
        requested_model:
            Model ID configured for this step.
        returned_model:
            Model ID reported by the provider, if received.
        input_tokens:
            Provider-reported input token count, or None when unavailable.
        output_tokens:
            Provider-reported output token count, or None when unavailable.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    excerpt_count: int = Field(
        ge=0, description="Length of the evidence prefix submitted."
    )
    requested_model: str = Field(description="Configured generation model ID.")
    returned_model: str | None = Field(
        default=None, description="Reported model ID, if received."
    )
    input_tokens: int | None = Field(
        default=None, ge=0, description="Reported input tokens, if available."
    )
    output_tokens: int | None = Field(
        default=None, ge=0, description="Reported output tokens, if available."
    )


class AnswerError(Exception):
    """A message failure classified for safe translation at the HTTP boundary.

    Attributes:
        code:
            Stable failure category without provider diagnostics.
        generation:
            Generation metadata available at failure, if the step was reached.
    """

    def __init__(
        self, code: AnswerErrorCode, *, generation: GenerationAttempt | None = None
    ) -> None:
        """Bind the safe category to the failure.

        Args:
            code:
                Stable failure category without provider diagnostics.
            generation:
                Generation metadata observed before the failure.
        """
        super().__init__(code)
        self.code: AnswerErrorCode = code
        self.generation: GenerationAttempt | None = generation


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
    """A provider proposal and the corresponding generation attempt.

    Attributes:
        proposal:
            Structured provider response.
        attempt:
            Excerpt selection and available provider metadata.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    proposal: ProposedAnswer = Field(description="Structured provider response.")
    attempt: GenerationAttempt = Field(description="Generation selection and usage.")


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
            Proposal and metadata for this generation step.

        Raises:
            AnswerError:
                The attempt failed. The error carries any available generation metadata.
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


class AnswerExecution(BaseModel):
    """In-memory capture for a single execution of the answer service.

    Attributes:
        index:
            Selected index specification, if known.
        top_k:
            Maximum number of requested hits.
        retrieval_configuration:
            Effective retrieval settings, absent in older evaluation records.
        proposal:
            Parsed provider proposal before citation checks, if received.
        ranked_evidence:
            Retrieved excerpts with available scores, if retrieval finished.
        sent_evidence:
            Exact excerpts submitted to generation, ordered by one-based citation ID.
            None means submission metadata is unavailable.
        generation:
            Generation selection and usage, or None if unavailable or never reached.
        query_embedding_attempted:
            Whether retrieval reached the query embedding call.
        query_embedding_input_tokens:
            Query embedding input tokens. None means unavailable or skipped.
        result:
            Final answer and citations on success, including abstentions.
        abstention_reason:
            Reason for an abstention, if one was returned.
        error_code:
            Safe execution error code on failure.
        retrieval_ms:
            Elapsed retrieval time in milliseconds, including query embedding.
        generation_ms:
            Elapsed generation step time in milliseconds, if entered.
        total_ms:
            Elapsed answer service time in milliseconds.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    index: IndexSpecification | None = Field(description="Selected index, if known.")
    top_k: int = Field(ge=1, description="Maximum number of requested hits.")
    retrieval_configuration: RetrievalConfiguration | None = Field(
        default=None, description="Effective retrieval settings, null in older records."
    )
    proposal: ProposedAnswer | None = Field(
        default=None, description="Parsed provider proposal, null if unavailable."
    )
    ranked_evidence: tuple[RankedEvidence, ...] | None = Field(
        description="Ranked hits, or null if retrieval did not finish."
    )
    sent_evidence: tuple[RankedEvidence, ...] | None = Field(
        description="Exact excerpts in citation ID order, or null if unavailable."
    )
    generation: GenerationAttempt | None = Field(
        description="Generation selection and available usage."
    )
    query_embedding_attempted: bool = Field(
        description="Whether retrieval reached the query embedding call."
    )
    query_embedding_input_tokens: int | None = Field(
        default=None, ge=0, description="Query embedding input tokens, if available."
    )
    result: AnswerMessageResult | None = Field(
        description="Returned answer, if successful."
    )
    abstention_reason: AbstentionReason | None = Field(
        description="Reason, if abstained."
    )
    error_code: AnswerErrorCode | None = Field(
        description="Safe error code, if failed."
    )
    retrieval_ms: float = Field(ge=0, description="Retrieval duration in milliseconds.")
    generation_ms: float | None = Field(
        ge=0, description="Generation step duration in milliseconds, if entered."
    )
    total_ms: float = Field(
        ge=0, description="Answer execution duration in milliseconds."
    )
