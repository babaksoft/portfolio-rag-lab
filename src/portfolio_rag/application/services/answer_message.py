"""Retrieve, generate, and resolve citations for one portfolio message."""

import re
from collections.abc import Callable
from time import perf_counter

from portfolio_rag.application.answers import (
    AbstentionReason,
    AnswerCitation,
    AnswerError,
    AnswerErrorCode,
    AnswerExecution,
    AnswerGenerator,
    AnswerMessageResult,
    GeneratedAnswer,
    GenerationAttempt,
)
from portfolio_rag.application.retrieval import (
    DEFAULT_TOP_K,
    IndexSpecification,
    InvalidQueryEmbeddingError,
    RankedEvidence,
    RetrievalIndexUnavailableError,
    RetrievalResult,
)
from portfolio_rag.application.services.retrieve_evidence import RetrieveEvidenceService

_INLINE_CITATION = re.compile(r"\[\s*[0-9]+\s*\]")
_ABSTENTION = "I don't have enough evidence in the portfolio to answer that question."


class AnswerMessageService:
    """Answer one message using the active portfolio index."""

    def __init__(
        self, retrieval: RetrieveEvidenceService, generator: AnswerGenerator
    ) -> None:
        """Bind the retrieval and generation dependencies.

        Args:
            retrieval:
                Use case that retrieves over the active index.
            generator:
                Generator that accepts ranked excerpts.
        """
        self._retrieval: RetrieveEvidenceService = retrieval
        self._generator: AnswerGenerator = generator

    async def execute(
        self, message: str, *, capture: Callable[[AnswerExecution], None] | None = None
    ) -> AnswerMessageResult:
        """Generate an answer and resolve every citation against sent evidence.

        Args:
            message:
                Validated nonblank question.
            capture:
                Optional callback receiving the execution after a result or expected
                failure. The record can contain portfolio excerpts and answer text.

        Returns:
            Cited answer or a user-visible abstention.

        Raises:
            AnswerError:
                The index is unavailable, a provider failed, or its answer is invalid.
        """
        record = _AnswerExecutionRecorder(capture)
        try:
            retrieval = await self._retrieve(message, record.on_index_selected)
            record.retrieval_completed(retrieval)
            if retrieval.evidence:
                record.generation_started()
                excerpts = tuple(item.chunk.text for item in retrieval.evidence)
                generated = await self._generator.generate(message, excerpts)
                record.generation_completed(generated.attempt)
                result = _resolve_answer(retrieval, generated)
            else:
                result = _abstain()
        except AnswerError as error:
            record.capture_failure(error)
            raise

        record.capture_result(result)
        return result

    async def _retrieve(
        self,
        message: str,
        on_index_selected: Callable[[IndexSpecification], None] | None,
    ) -> RetrievalResult:
        """Retrieve evidence and classify expected lookup failures.

        Args:
            message:
                Question to retrieve against.
            on_index_selected:
                Optional callback receiving the selected index before embedding.

        Returns:
            Ranked excerpts and the selected index.

        Raises:
            AnswerError:
                The index is unavailable or query embedding failed.
        """
        try:
            if on_index_selected is None:
                return await self._retrieval.execute(message)
            return await self._retrieval.execute(
                message, on_index_selected=on_index_selected
            )
        except RetrievalIndexUnavailableError:
            raise AnswerError("index_unavailable") from None
        except InvalidQueryEmbeddingError:
            raise AnswerError("provider_unavailable") from None


class _AnswerExecutionRecorder:
    """Collect timing and evidence for one answer service call."""

    def __init__(self, capture: Callable[[AnswerExecution], None] | None) -> None:
        """Start recording an answer execution.

        Args:
            capture:
                Optional callback receiving the execution at the end of the call.
        """
        self._started: float = perf_counter()
        self._callback: Callable[[AnswerExecution], None] | None = capture
        self._index: IndexSpecification | None = None
        self._ranked_evidence: tuple[RankedEvidence, ...] | None = None
        self._retrieval_finished: float | None = None
        self._generation: GenerationAttempt | None = None
        self._generation_started: float | None = None
        self._generation_finished: float | None = None

    @property
    def on_index_selected(self) -> Callable[[IndexSpecification], None] | None:
        """Get the index selection hook for this execution.

        Returns:
            A hook that records the selected index when capture is enabled.
        """
        return self._record_index if self._callback is not None else None

    def _record_index(self, index: IndexSpecification) -> None:
        """Retain the selected index even if retrieval subsequently fails.

        Args:
            index:
                Index selected for the query.
        """
        self._index = index

    def retrieval_completed(self, retrieval: RetrievalResult) -> None:
        """Record the retrieval end time and ranked hits.

        Args:
            retrieval:
                Ranked excerpts and the index used to find them.
        """
        self._retrieval_finished = perf_counter()
        self._index = retrieval.index
        self._ranked_evidence = retrieval.evidence

    def generation_started(self) -> None:
        """Record the generation start time."""
        self._generation_started = perf_counter()

    def generation_completed(self, attempt: GenerationAttempt) -> None:
        """Retain generation metadata before citation resolution.

        Args:
            attempt:
                Evidence selection and available provider usage.
        """
        self._generation_finished = perf_counter()
        self._generation = attempt

    def capture_result(self, result: AnswerMessageResult) -> None:
        """Deliver the execution for a completed answer.

        Args:
            result:
                Resolved answer or abstention.
        """
        self._capture(result=result)

    def capture_failure(self, error: AnswerError) -> None:
        """Deliver the execution for an expected failure.

        Args:
            error:
                Classified failure with any available generation metadata.
        """
        if self._generation is None:
            self._generation = error.generation
        self._capture(error_code=error.code)

    def _capture(
        self,
        *,
        result: AnswerMessageResult | None = None,
        error_code: AnswerErrorCode | None = None,
    ) -> None:
        """Build and deliver the execution record if requested.

        Args:
            result:
                Resolved answer or abstention on success.
            error_code:
                Safe classification on failure.
        """
        if self._callback is None:
            return

        finished = perf_counter()
        retrieval_finished = self._retrieval_finished or finished
        generation_ms = None
        if self._generation_started is not None:
            generation_finished = self._generation_finished or finished
            generation_ms = (generation_finished - self._generation_started) * 1000

        self._callback(
            AnswerExecution(
                index=self._index,
                top_k=DEFAULT_TOP_K,
                ranked_evidence=self._ranked_evidence,
                sent_evidence=self._sent_evidence(),
                generation=self._generation,
                query_embedding_attempted=self._index is not None
                and (
                    self._ranked_evidence is not None
                    or error_code != "index_unavailable"
                ),
                result=result,
                abstention_reason=self._abstention_reason(result),
                error_code=error_code,
                retrieval_ms=(retrieval_finished - self._started) * 1000,
                generation_ms=generation_ms,
                total_ms=(finished - self._started) * 1000,
            )
        )

    def _sent_evidence(self) -> tuple[RankedEvidence, ...] | None:
        """Identify the ranked prefix submitted to generation.

        Returns:
            The submitted excerpts, or None when submission metadata is unavailable.
        """
        if self._generation_started is None:
            return ()

        evidence = self._ranked_evidence
        if self._generation is None or evidence is None:
            return None

        count = self._generation.excerpt_count
        if count > len(evidence):
            return None
        return evidence[:count]

    def _abstention_reason(
        self, result: AnswerMessageResult | None
    ) -> AbstentionReason | None:
        """Determine why the execution abstained.

        Args:
            result:
                Resolved answer, if the execution completed.

        Returns:
            The abstention reason, or None for answers and failures.
        """
        if result is None or result.status != "abstained":
            return None
        if not self._ranked_evidence:
            return "no_hits"
        if self._generation is not None and self._generation.excerpt_count:
            return "model_abstained"
        return "no_excerpt_fit"


def _abstain() -> AnswerMessageResult:
    """Build the standard abstention for insufficient evidence.

    Returns:
        The standard user-visible abstention.
    """
    return AnswerMessageResult(status="abstained", answer=_ABSTENTION, citations=())


def _resolve_answer(
    retrieval: RetrievalResult, generated: GeneratedAnswer
) -> AnswerMessageResult:
    """Resolve the proposed chunk IDs in the prefix actually sent to generation.

    Args:
        retrieval:
            Original ranked evidence and its index version.
        generated:
            Structured proposal and the size of the selected prefix.

    Returns:
        The resolved answer or a standard abstention.

    Raises:
        AnswerError:
            The proposal contradicts its status or has missing or unknown citations.
    """
    proposal = generated.proposal
    excerpt_count = generated.attempt.excerpt_count
    if excerpt_count > len(retrieval.evidence):
        raise AnswerError("invalid_answer")
    if proposal.status == "abstained" and not proposal.claims:
        return _abstain()
    if proposal.status != "answered" or not proposal.claims:
        raise AnswerError("invalid_answer")

    passages: list[str] = []
    cited_ids: dict[int, None] = {}
    for claim in proposal.claims:
        text = claim.text.strip()
        chunk_ids = tuple(dict.fromkeys(claim.chunk_ids))
        if (
            not text
            or _INLINE_CITATION.search(text)
            or not chunk_ids
            or any(not 1 <= chunk_id <= excerpt_count for chunk_id in chunk_ids)
        ):
            raise AnswerError("invalid_answer")
        markers = " ".join(f"[{chunk_id}]" for chunk_id in chunk_ids)
        passages.append(f"{text} {markers}")
        cited_ids.update(dict.fromkeys(chunk_ids))

    citations = tuple(
        AnswerCitation(
            **retrieval.evidence[chunk_id - 1].chunk.model_dump(),
            chunk_id=chunk_id,
            corpus_version=retrieval.index.corpus_version,
        )
        for chunk_id in cited_ids
    )
    return AnswerMessageResult(
        status="answered", answer="\n\n".join(passages), citations=citations
    )
