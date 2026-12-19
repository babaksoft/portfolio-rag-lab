"""Combine saved benchmark results, scores, and human fact judgments offline."""

from decimal import Decimal
from json import dumps
from pathlib import Path
from typing import Literal

from pydantic import Field

from portfolio_rag.application.services import (
    EvaluationCaseScore,
    FaithfulnessCaseScore,
)
from portfolio_rag.composition.evaluation_scoring import EvaluationScores
from portfolio_rag.composition.faithfulness_scoring import FaithfulnessScores
from portfolio_rag.infrastructure.corpus import EvaluationCase
from portfolio_rag.infrastructure.evaluation import (
    CaseRecord,
    RunDigests,
    SavedRun,
    load_saved_run,
    write_text_artifact,
)

type _Judgment = Literal["covered", "not_covered"]
_MARKDOWN_ENTITIES = str.maketrans(
    {char: f"&#{ord(char)};" for char in "\\`*_[]<>#&!|~"}
)


class _FactReview(RunDigests):
    """Human judgments tied to the exact saved benchmark inputs.

    Attributes:
        schema_version:
            Version of the review format.
        cases:
            Case IDs mapped to one-based fact numbers as JSON object keys.
            Omitted facts have no judgment.
    """

    schema_version: Literal[1] = Field(default=1, description="Review format version.")
    cases: dict[str, dict[str, _Judgment]] = Field(
        description="Judgments by case ID and one-based fact number in evaluation.json."
    )


def report_saved_run(
    directory: Path, *, faithfulness: Path | None = None, review: Path | None = None
) -> Path:
    """Write a Markdown report from a completed and deterministically scored run.

    Args:
        directory:
            Directory containing the saved benchmark and scores.json.
        faithfulness:
            Optional path to one saved Faithfulness scoring pass.
        review:
            Optional path to a complete or partial human review.

    Returns:
        Path of the regenerated report.md.

    Raises:
        OSError:
            An input could not be read or the report could not be written.
        ValueError:
            An input is invalid or does not match the saved run.
    """
    run = load_saved_run(directory)
    scores = EvaluationScores.model_validate_json(
        (directory / "scores.json").read_bytes()
    )
    judged = (
        FaithfulnessScores.model_validate_json(faithfulness.read_bytes())
        if faithfulness is not None
        else None
    )
    case_ids = tuple(record.case_id for record in run.records)
    for artifact in (scores, judged):
        if artifact is None:
            continue
        if _digests(artifact) != run.digests:
            raise ValueError("Score artifact digests do not match the saved run")
        if tuple(case.case_id for case in artifact.cases) != case_ids:
            raise ValueError(
                "Score artifact case IDs or order do not match the saved run"
            )
    if (scores.top_k, scores.case_count, scores.execution_errors) != (
        run.manifest.top_k,
        run.manifest.case_count,
        run.manifest.execution_errors,
    ):
        raise ValueError("Deterministic score metadata does not match the saved run")

    judgments = _load_review(run, review) if review is not None else {}
    lines = _report_summary(run, scores, judged)
    faithfulness_cases = {item.case_id: item for item in judged.cases} if judged else {}
    for case, record, score in zip(
        run.dataset.cases, run.records, scores.cases, strict=True
    ):
        lines.extend(
            _case_details(
                case,
                record,
                score,
                faithfulness_cases.get(case.case_id),
                judgments.get(case.case_id, {}),
            )
        )

    destination = directory / "report.md"
    if any(
        path is not None and path.resolve() == destination.resolve()
        for path in (review, faithfulness)
    ):
        raise ValueError("Report output must differ from its input files")
    write_text_artifact(destination, "\n".join(lines) + "\n", replace=True)
    return destination


def _digests(artifact: RunDigests) -> RunDigests:
    """Extract only the run identity fields from a score or review.

    Args:
        artifact:
            Parsed score or review with run digests.

    Returns:
        The hashes of the three run inputs.
    """
    return RunDigests(
        manifest_sha256=artifact.manifest_sha256,
        dataset_sha256=artifact.dataset_sha256,
        cases_sha256=artifact.cases_sha256,
    )


def _load_review(run: SavedRun, path: Path) -> dict[str, dict[str, _Judgment]]:
    """Validate a review against available answers and their numbered facts.

    Args:
        run:
            Complete run that owns the cases and returned answers.
        path:
            Saved JSON review.

    Returns:
        Validated judgments by case ID and fact number.

    Raises:
        OSError:
            The review file could not be read.
        ValueError:
            A run digest, case ID, fact number, or judgment is invalid.
    """
    review = _FactReview.model_validate_json(path.read_bytes())
    if _digests(review) != run.digests:
        raise ValueError("Review digests do not match the saved run")

    fact_numbers = {
        case.case_id: {str(number) for number in range(1, len(case.required_facts) + 1)}
        if record.execution.result and record.execution.result.status == "answered"
        else set()
        for case, record in zip(run.dataset.cases, run.records, strict=True)
    }
    for case_id, judgments in review.cases.items():
        if case_id not in fact_numbers:
            raise ValueError(f"{case_id}: review case ID is absent from the saved run")
        if judgments.keys() - fact_numbers[case_id]:
            raise ValueError(f"{case_id}: invalid fact number or no answer to review")
    return review.cases


def _report_summary(
    run: SavedRun, scores: EvaluationScores, faithfulness: FaithfulnessScores | None
) -> list[str]:
    """Render aggregate scores and a copyable, run-bound review input.

    Args:
        run:
            Saved run and its input digests.
        scores:
            Validated deterministic scores.
        faithfulness:
            Selected scoring pass, if provided.

    Returns:
        Markdown lines preceding the case details.
    """
    strategy = run.manifest.retrieval.strategy if run.manifest.retrieval else "vector"
    lines = [
        "# Evaluation report",
        "",
        f"Index `{run.manifest.index_id}` · {scores.case_count} cases · "
        f"{scores.execution_errors} execution errors · "
        f"Retrieval `{strategy}` (top {run.manifest.top_k})",
        "",
        "| Metric | Mean | Cases |",
        "| --- | ---: | ---: |",
    ]
    for label, metric in (
        (f"Recall@{scores.top_k}", scores.recall_at_k),
        ("Citation validity", scores.citation_validity),
        ("Outcome accuracy", scores.outcome_accuracy),
    ):
        lines.append(f"| {label} | {_display(metric.mean)} | {metric.denominator} |")
    if faithfulness is None:
        lines.extend(["", "Faithfulness artifact not supplied."])
    else:
        judge = faithfulness.judge
        lines.extend(
            [
                f"| Faithfulness | {_display(faithfulness.mean)} | {faithfulness.scored_count} |",
                "",
                f"Judge {_plain_text(judge.model)} · Ragas {_plain_text(judge.ragas_version)} "
                f"· {judge.max_output_tokens} max output tokens per request",
            ]
        )

    costs = [record.total_usd for record in run.records if record.total_usd is not None]
    lines.extend(
        [
            "",
            f"Known answer-path cost subtotal: ${sum(costs):f} "
            f"({len(costs)}/{len(run.records)} cases have complete estimates).",
            "",
            "## Required-fact review input",
            "",
            "Copy this JSON into a review file, then add judgments by case ID and fact number.",
            "",
            "```json",
            dumps(
                {"schema_version": 1, **run.digests.model_dump(), "cases": {}}, indent=2
            ),
            "```",
            "",
            "## Cases",
        ]
    )
    return lines


def _case_details(
    case: EvaluationCase,
    record: CaseRecord,
    score: EvaluationCaseScore,
    faithfulness: FaithfulnessCaseScore | None,
    judgments: dict[str, _Judgment],
) -> list[str]:
    """Render one answer and the diagnostics needed to assess it.

    Args:
        case:
            Question and expectations from the retained dataset.
        record:
            Saved execution; usage and estimates cover only the answer path.
        score:
            Deterministic scores for this case.
        faithfulness:
            Faithfulness score or status for this case, if a pass was selected.
        judgments:
            Human judgments by fact number, possibly incomplete.

    Returns:
        Markdown for this case in the report.
    """
    execution = record.execution
    result = execution.result
    generation = execution.generation
    outcome = (
        f"{result.status}" if result else f"execution error (`{execution.error_code}`)"
    )
    if execution.abstention_reason:
        outcome += f" (`{execution.abstention_reason}`)"
    judge_score = "artifact not supplied"
    if faithfulness is not None:
        judge_score = (
            _display(faithfulness.score)
            if faithfulness.status == "scored"
            else f"`{faithfulness.status}`"
        )
    lines = [
        "",
        f"### {case.case_id}",
        "",
        f"**Question** {_plain_text(case.question)}",
        "",
        f"- Expected {score.expected_status}. Observed {outcome}.",
        f"- Recall {_display(score.recall_at_k)} · citations {_display(score.citations_valid)} "
        f"· outcome match {_display(score.outcome_correct)} · Faithfulness {judge_score}",
        f"- Latency (ms) · total {execution.total_ms:.2f} · retrieval {execution.retrieval_ms:.2f} "
        f"· generation {_display(execution.generation_ms)}",
        f"- Tokens · query input {_display(execution.query_embedding_input_tokens)} "
        f"· generation input {_display(generation.input_tokens if generation else None)} "
        f"· generation output {_display(generation.output_tokens if generation else None)}",
        f"- Estimated cost (USD) · total {_display(record.total_usd)} "
        f"· query {_display(record.query_embedding_usd)} · generation {_display(record.generation_usd)}",
    ]
    if result is not None:
        lines.extend(
            [
                "",
                *(
                    f"> {_plain_text(line)}" if line.strip() else ">"
                    for line in result.answer.splitlines()
                ),
            ]
        )

    if not case.required_facts:
        lines.extend(["", "Required facts: none."])
        return lines
    if result is None or result.status != "answered":
        lines.extend(
            [
                "",
                f"Required facts: {len(case.required_facts)} unavailable for review (no answer).",
                "",
            ]
        )
        lines.extend(
            f"{number}. {_plain_text(fact)}"
            for number, fact in enumerate(case.required_facts, start=1)
        )
    else:
        covered = sum(judgment == "covered" for judgment in judgments.values())
        total = len(case.required_facts)
        coverage = (
            f"{covered}/{len(judgments)} judged facts covered"
            if judgments
            else "No judgments"
        )
        lines.extend(
            ["", f"Required facts: {coverage} · {len(judgments)}/{total} reviewed.", ""]
        )
        for number, fact in enumerate(case.required_facts, start=1):
            status = judgments.get(str(number), "unreviewed").replace("_", " ")
            lines.append(f"{number}. **{status}** — {_plain_text(fact)}")
    return lines


def _display(value: bool | float | int | Decimal | None) -> str:
    """Format a saved metric, usage count, or cost for the report.

    Args:
        value:
            Value to display, with None representing unavailable data.

    Returns:
        Display text retaining the distinction between zero and missing.
    """
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "pass" if value else "fail"
    if isinstance(value, Decimal):
        return format(value, "f")
    return str(value)


def _plain_text(value: str) -> str:
    """Quote user, dataset, or provider text for literal Markdown display.

    Args:
        value:
            Text that may contain Markdown punctuation or HTML.

    Returns:
        Single-line Markdown-safe text.
    """
    return " ".join(value.splitlines()).translate(_MARKDOWN_ENTITIES)
