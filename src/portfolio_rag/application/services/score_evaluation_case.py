"""Score one saved answer execution using deterministic evidence checks."""

import re
from collections.abc import Iterable

from pydantic import BaseModel, ConfigDict, Field

from portfolio_rag.application.answers import (
    AnswerCitation,
    AnswerErrorCode,
    AnswerExecution,
    AnswerStatus,
)
from portfolio_rag.application.retrieval import EvidenceChunk

_INLINE_CITATION = re.compile(r"\[\s*([0-9]+)\s*\]")
type _EvidenceLocation = tuple[str, int, int]


class EvaluationCaseScore(BaseModel):
    """Deterministic scores and outcome diagnostics for one saved case.

    Attributes:
        case_id:
            Stable case ID from the saved dataset.
        expected_status:
            Expected answer or abstention status.
        actual_status:
            Returned status, or null on execution error.
        error_code:
            Classified execution error, or null on success.
        expected_ranges:
            Number of distinct expected evidence ranges.
        covered_ranges:
            Fully covered ranges, or null when recall is inapplicable.
        recall_at_k:
            Fraction of expected ranges covered, or null when unscored.
        citations_valid:
            Whether the returned answer passed citation checks, or null without an answer.
        outcome_correct:
            Whether the returned status matched expectations, or null without a result.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    case_id: str = Field(description="Stable case ID from the saved dataset.")
    expected_status: AnswerStatus = Field(description="Expected response status.")
    actual_status: AnswerStatus | None = Field(description="Returned status, if any.")
    error_code: AnswerErrorCode | None = Field(description="Execution error, if any.")
    expected_ranges: int = Field(description="Number of distinct expected ranges.")
    covered_ranges: int | None = Field(description="Full ranges found, if scored.")
    recall_at_k: float | None = Field(description="Case recall fraction, if scored.")
    citations_valid: bool | None = Field(
        description="Answer citation check, if scored."
    )
    outcome_correct: bool | None = Field(
        description="Returned status match, if scored."
    )


class ScoreEvaluationCaseService:
    """Evaluate the retrieval, citations, and status of a saved execution."""

    def execute(
        self,
        *,
        case_id: str,
        expected_status: AnswerStatus,
        expected_evidence: Iterable[_EvidenceLocation],
        execution: AnswerExecution,
        corpus_version: str,
    ) -> EvaluationCaseScore:
        """Score the captured stages that have the required inputs.

        Args:
            case_id:
                Stable case ID from the saved dataset.
            expected_status:
                Expected successful response status.
            expected_evidence:
                Expected locations as source ID and inclusive start and end lines.
            execution:
                Evidence and outcome recorded through the normal answer path.
            corpus_version:
                Corpus version pinned by the run.

        Returns:
            Per-case scores with nulls for unavailable or inapplicable metrics.
        """
        locations = set(expected_evidence)
        covered = None
        if locations and execution.ranked_evidence is not None:
            chunks = sorted(
                (hit.chunk for hit in execution.ranked_evidence[: execution.top_k]),
                key=lambda chunk: chunk.start_line,
            )
            covered = sum(_covers(location, chunks) for location in locations)

        result = execution.result
        actual_status = result.status if result is not None else None
        return EvaluationCaseScore(
            case_id=case_id,
            expected_status=expected_status,
            actual_status=actual_status,
            error_code=execution.error_code,
            expected_ranges=len(locations),
            covered_ranges=covered,
            recall_at_k=covered / len(locations) if covered is not None else None,
            citations_valid=_citations_valid(execution, corpus_version)
            if actual_status == "answered"
            else None,
            outcome_correct=actual_status == expected_status
            if actual_status is not None
            else None,
        )


def _covers(location: _EvidenceLocation, chunks: list[EvidenceChunk]) -> bool:
    """Check that the union of same-source chunks covers the entire location.

    Args:
        location:
            Source and inclusive line range to cover.
        chunks:
            Retrieved chunks sorted by starting line.

    Returns:
        Whether there is continuous coverage through the last required line.
    """
    source_id, next_line, end_line = location
    for chunk in chunks:
        if chunk.start_line > next_line:
            break
        if chunk.source_id == source_id and chunk.end_line >= next_line:
            next_line = chunk.end_line + 1
            if next_line > end_line:
                return True
    return False


def _citations_valid(execution: AnswerExecution, corpus_version: str) -> bool:
    """Check returned markers and citation payloads against the sent excerpts.

    Args:
        execution:
            Saved answer and submitted context.
        corpus_version:
            Corpus version pinned by the run.

    Returns:
        Whether the answer has matching markers and exact citation payloads.
    """
    result = execution.result
    sent = execution.sent_evidence
    if result is None or not sent or not result.citations:
        return False

    markers = list(dict.fromkeys(_INLINE_CITATION.findall(result.answer)))
    if markers != [str(citation.chunk_id) for citation in result.citations]:
        return False

    return all(
        citation.chunk_id <= len(sent)
        and citation
        == AnswerCitation(
            **sent[citation.chunk_id - 1].chunk.model_dump(),
            chunk_id=citation.chunk_id,
            corpus_version=corpus_version,
        )
        for citation in result.citations
    )
