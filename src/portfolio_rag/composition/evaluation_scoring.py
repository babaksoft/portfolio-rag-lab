"""Read completed benchmark runs and publish deterministic score artifacts."""

from collections.abc import Iterable
from math import fsum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from portfolio_rag.application.services import (
    EvaluationCaseScore,
    ScoreEvaluationCaseService,
)
from portfolio_rag.infrastructure.evaluation import (
    load_saved_run,
    write_score_artifact,
)


class _MetricSummary(BaseModel):
    """Aggregate over cases eligible for one metric.

    Attributes:
        numerator:
            Sum of case scores, counting passing boolean checks as one each.
        denominator:
            Number of eligible cases.
        mean:
            Numerator divided by denominator, or null without eligible cases.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    numerator: float = Field(description="Sum of the included case scores.")
    denominator: int = Field(description="Number of cases included in the mean.")
    mean: float | None = Field(description="Mean case score, or null with no cases.")


class _RunScores(BaseModel):
    """Offline scores tied to the exact saved benchmark inputs.

    Attributes:
        schema_version:
            Version of the score format and deterministic scoring rules.
        manifest_sha256:
            SHA-256 of the input manifest bytes.
        dataset_sha256:
            SHA-256 of the input dataset bytes.
        cases_sha256:
            SHA-256 of the input case record bytes.
        top_k:
            Retrieval cutoff recorded by the saved run.
        case_count:
            Total dataset cases, including execution errors.
        execution_errors:
            Cases with a classified execution error.
        recall_at_k:
            Mean per-case recall over cases with expectations and retrieval results.
        citation_validity:
            Fraction of returned answers that passed all citation checks.
        outcome_accuracy:
            Fraction of returned results with the expected status.
        cases:
            Case scores in saved dataset order.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal[1] = Field(default=1, description="Scoring format version.")
    manifest_sha256: str = Field(description="SHA-256 of the saved run manifest.")
    dataset_sha256: str = Field(description="SHA-256 of the saved evaluation dataset.")
    cases_sha256: str = Field(description="SHA-256 of the saved case records.")
    top_k: int = Field(description="Saved retrieval cutoff used for recall.")
    case_count: int = Field(description="Total cases in the completed run.")
    execution_errors: int = Field(
        description="Cases with a classified execution error."
    )
    recall_at_k: _MetricSummary = Field(description="Macro-average retrieval recall.")
    citation_validity: _MetricSummary = Field(
        description="Passing citation check rate."
    )
    outcome_accuracy: _MetricSummary = Field(
        description="Expected response status rate."
    )
    cases: tuple[EvaluationCaseScore, ...] = Field(description="Ordered case scores.")


def score_saved_run(directory: Path) -> Path:
    """Score one completed run and atomically replace its scores.json sidecar.

    Args:
        directory:
            Directory containing the saved manifest, dataset, and case records.

    Returns:
        Path of the deterministic score artifact.

    Raises:
        OSError:
            An input could not be read or the score artifact could not be written.
        ValueError:
            Run data is incomplete, incompatible, or inconsistent.
    """
    run = load_saved_run(directory)
    scorer = ScoreEvaluationCaseService()
    scores = tuple(
        scorer.execute(
            case_id=case.case_id,
            expected_status="answered"
            if case.expected_outcome == "answer"
            else "abstained",
            expected_evidence=(
                (location.source_id, location.start_line, location.end_line)
                for location in case.expected_evidence
            ),
            execution=record.execution,
            corpus_version=run.dataset.corpus_version,
        )
        for case, record in zip(run.dataset.cases, run.records, strict=True)
    )
    report = _RunScores(
        manifest_sha256=run.digests.manifest_sha256,
        dataset_sha256=run.digests.dataset_sha256,
        cases_sha256=run.digests.cases_sha256,
        top_k=run.manifest.top_k,
        case_count=len(scores),
        execution_errors=sum(score.error_code is not None for score in scores),
        recall_at_k=_summarize([score.recall_at_k for score in scores]),
        citation_validity=_summarize([score.citations_valid for score in scores]),
        outcome_accuracy=_summarize([score.outcome_correct for score in scores]),
        cases=scores,
    )
    destination = directory / "scores.json"
    write_score_artifact(destination, report, replace=True)
    return destination


def _summarize(scores: Iterable[float | bool | None]) -> _MetricSummary:
    """Average eligible case scores and retain the denominator.

    Args:
        scores:
            Metric values, with null for cases outside the denominator.

    Returns:
        The summed scores, eligible case count, and mean when defined.
    """
    eligible = [score for score in scores if score is not None]
    numerator = fsum(eligible)
    return _MetricSummary(
        numerator=numerator,
        denominator=len(eligible),
        mean=numerator / len(eligible) if eligible else None,
    )
