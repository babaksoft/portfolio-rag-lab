"""Read completed benchmark runs and publish deterministic score artifacts."""

from collections.abc import Iterable
from hashlib import sha256
from math import fsum
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from portfolio_rag.application.services import (
    EvaluationCaseScore,
    ScoreEvaluationCaseService,
)
from portfolio_rag.infrastructure.corpus import EvaluationDataset
from portfolio_rag.infrastructure.evaluation import CaseRecord, RunManifest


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
    manifest_bytes = (directory / "manifest.json").read_bytes()
    manifest = RunManifest.model_validate_json(manifest_bytes)
    if manifest.state != "complete":
        raise ValueError("Only complete runs can be scored")

    dataset_bytes = (directory / "evaluation.json").read_bytes()
    dataset_digest = sha256(dataset_bytes).hexdigest()
    if dataset_digest != manifest.dataset_sha256:
        raise ValueError("Saved dataset digest does not match the manifest")
    dataset = EvaluationDataset.model_validate_json(dataset_bytes)

    case_bytes = (directory / "cases.jsonl").read_bytes()
    records = tuple(
        CaseRecord.model_validate_json(line) for line in case_bytes.splitlines()
    )
    _validate_run(manifest, dataset, records)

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
            corpus_version=dataset.corpus_version,
        )
        for case, record in zip(dataset.cases, records, strict=True)
    )
    report = _RunScores(
        manifest_sha256=sha256(manifest_bytes).hexdigest(),
        dataset_sha256=dataset_digest,
        cases_sha256=sha256(case_bytes).hexdigest(),
        top_k=manifest.top_k,
        case_count=len(scores),
        execution_errors=sum(score.error_code is not None for score in scores),
        recall_at_k=_summarize([score.recall_at_k for score in scores]),
        citation_validity=_summarize([score.citations_valid for score in scores]),
        outcome_accuracy=_summarize([score.outcome_correct for score in scores]),
        cases=scores,
    )
    destination = directory / "scores.json"
    with NamedTemporaryFile(dir=directory, delete=False) as pending:
        temporary = Path(pending.name)
        try:
            pending.write((report.model_dump_json(indent=2) + "\n").encode("utf-8"))
            pending.close()
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)
    return destination


def _validate_run(
    manifest: RunManifest, dataset: EvaluationDataset, records: tuple[CaseRecord, ...]
) -> None:
    """Check input alignment before attributing scores to a completed run.

    Args:
        manifest:
            Saved completed run metadata.
        dataset:
            Retained benchmark expectations.
        records:
            Saved case executions in file order.

    Raises:
        ValueError:
            Case, corpus, index, cutoff, or outcome metadata is inconsistent.
    """
    case_ids = tuple(case.case_id for case in dataset.cases)
    if (
        len(set(case_ids)) != len(case_ids)
        or manifest.case_count != len(case_ids)
        or tuple(record.case_id for record in records) != case_ids
    ):
        raise ValueError("Saved case IDs or order do not match the dataset")
    if (
        dataset.corpus_version != manifest.index.corpus_version
        or manifest.index_id != manifest.index.index_id
    ):
        raise ValueError("Saved corpus or index does not match the manifest")
    if manifest.execution_errors != sum(
        record.execution.error_code is not None for record in records
    ):
        raise ValueError("Saved execution error count does not match the manifest")
    for record in records:
        execution = record.execution
        if (
            execution.top_k != manifest.top_k
            or execution.index not in (None, manifest.index)
            or (execution.result is None) == (execution.error_code is None)
        ):
            raise ValueError(f"{record.case_id}: inconsistent saved execution metadata")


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
