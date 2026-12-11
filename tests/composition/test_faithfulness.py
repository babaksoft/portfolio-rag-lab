"""Verify Faithfulness scoring and reporting of saved benchmark artifacts."""

from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from json import dumps, loads
from pathlib import Path
from subprocess import run
from sys import executable
from unittest.mock import AsyncMock, call

import pytest

from portfolio_rag.application import (
    AnswerExecution,
    AnswerMessageResult,
    AnswerStatus,
    EvidenceChunk,
    FaithfulnessJudgeError,
    GenerationAttempt,
    IndexSpecification,
    RankedEvidence,
)
from portfolio_rag.composition import (
    report_saved_run,
    score_saved_faithfulness,
    score_saved_run,
)
from portfolio_rag.infrastructure.corpus import EvaluationDataset
from portfolio_rag.infrastructure.evaluation import (
    CaseRecord,
    Pricing,
    RagasJudgeSettings,
    RunManifest,
    load_saved_run,
    write_manifest,
)

pytestmark = [pytest.mark.anyio, pytest.mark.parametrize("anyio_backend", ["asyncio"])]

_QUESTION = "What does the manifest preserve?"
_SUPPORTED = "The manifest preserves provenance. [1]"
_UNSUPPORTED = "The manifest preserves every user's password. [1]"
_CONTEXT = [
    "The manifest records the original source.",
    "The manifest preserves provenance.",
]


def _write_reviewed_run(directory: Path) -> None:
    """Save benchmark cases with known support and execution outcomes.

    Args:
        directory:
            Directory for the fixture's three saved files.
    """
    sources = [
        RankedEvidence(
            chunk=EvidenceChunk(
                source_id="fixture",
                origin_url="https://example.com/fixture",
                start_line=line,
                end_line=line,
                text=excerpt,
            ),
            distance=0.1 * line,
        )
        for line, excerpt in enumerate(
            [*_CONTEXT, "The manifest preserves every user's password."], start=1
        )
    ]
    index = IndexSpecification(
        corpus_version="a" * 64,
        chunking_revision="fixture",
        embedding_model="fake/embed",
    )
    cases: dict[str, tuple[AnswerStatus, str]] = {
        "supported": ("answered", _SUPPORTED),
        "unsupported": ("answered", _UNSUPPORTED),
        "abstention": ("abstained", "Insufficient evidence."),
        "execution-error": ("answered", ""),
        "missing-context": ("answered", _SUPPORTED),
        "undefined": ("answered", "Thank you."),
        "judge-error": ("answered", _SUPPORTED),
    }
    dataset = EvaluationDataset.model_validate(
        {
            "schema_version": 1,
            "corpus_version": index.corpus_version,
            "cases": tuple(
                {
                    "case_id": case_id,
                    "question": _QUESTION,
                    "expected_outcome": "abstain"
                    if case_id == "abstention"
                    else "answer",
                    **(
                        {}
                        if case_id == "abstention"
                        else {
                            "required_facts": (
                                "The manifest preserves provenance.",
                                "The manifest records the original source.",
                                "The manifest retains the source revision.",
                            ),
                            "expected_evidence": (
                                {
                                    "source_id": "fixture",
                                    "start_line": 1,
                                    "end_line": 2,
                                },
                            ),
                        }
                    ),
                }
                for case_id in cases
            ),
        }
    )
    dataset_bytes = dataset.model_dump_json().encode()
    (directory / "evaluation.json").write_bytes(dataset_bytes)

    records = [
        CaseRecord(
            case_id=case_id,
            execution=AnswerExecution(
                index=index,
                top_k=3,
                ranked_evidence=tuple(sources),
                sent_evidence=None
                if case_id == "missing-context"
                else tuple(sources[:2]),
                generation=GenerationAttempt(
                    excerpt_count=2,
                    requested_model="fake/answer",
                    input_tokens=20,
                    output_tokens=7,
                )
                if case_id == "supported"
                else None,
                query_embedding_attempted=case_id == "supported",
                query_embedding_input_tokens=5 if case_id == "supported" else None,
                result=AnswerMessageResult(status=status, answer=answer, citations=())
                if answer
                else None,
                abstention_reason="model_abstained" if status == "abstained" else None,
                error_code=None if answer else "provider_timeout",
                retrieval_ms=0,
                generation_ms=0,
                total_ms=12.5 if case_id == "supported" else 0,
            ),
            query_embedding_usd=Decimal("0.00001") if case_id == "supported" else None,
            generation_usd=Decimal("0.00002") if case_id == "supported" else None,
            total_usd=Decimal("0.00003") if case_id == "supported" else None,
        )
        for case_id, (status, answer) in cases.items()
    ]
    (directory / "cases.jsonl").write_text(
        "\n".join(record.model_dump_json() for record in records) + "\n",
        encoding="utf-8",
    )
    timestamp = datetime(2026, 12, 11, tzinfo=UTC)
    write_manifest(
        directory,
        RunManifest(
            state="complete",
            started_at=timestamp,
            finished_at=timestamp,
            revision=None,
            dirty=None,
            dataset_sha256=sha256(dataset_bytes).hexdigest(),
            index_id=index.index_id,
            index=index,
            top_k=3,
            pricing=Pricing(
                as_of=timestamp.date(),
                source="Synthetic rates for tests",
                embedding_model="fake/embed",
                generation_model="fake/answer",
                embedding_input=Decimal(0),
                generation_input=Decimal(0),
                generation_output=Decimal(0),
            ),
            case_count=len(records),
            execution_errors=1,
        ),
    )


async def test_scores_saved_answers_against_only_sent_context(tmp_path: Path) -> None:
    """Verify exact judge inputs, per-case statuses, and retained scoring passes.

    Args:
        tmp_path:
            Directory for the saved run and two scoring passes.
    """
    _write_reviewed_run(tmp_path)
    output = tmp_path / "faithfulness.json"
    judge = AsyncMock(side_effect=[1.0, 0.0, float("nan"), FaithfulnessJudgeError()])
    settings = RagasJudgeSettings(model="stub-judge", ragas_version="stub-version")

    assert await score_saved_faithfulness(tmp_path, output, settings, judge) == 1
    assert judge.await_args_list == [
        call(_QUESTION, answer, _CONTEXT)
        for answer in (_SUPPORTED, _UNSUPPORTED, "Thank you.", _SUPPORTED)
    ]
    artifact = loads(output.read_bytes())
    assert artifact["judge"] == settings.model_dump()
    for name in ("manifest", "evaluation", "cases"):
        extension = "jsonl" if name == "cases" else "json"
        digest = sha256((tmp_path / f"{name}.{extension}").read_bytes()).hexdigest()
        assert (
            artifact[f"{'dataset' if name == 'evaluation' else name}_sha256"] == digest
        )
    assert artifact["schema_version"] == 1
    assert artifact["scored_count"] == 2
    assert artifact["mean"] == 0.5
    assert [
        (row["case_id"], row["status"], row["score"]) for row in artifact["cases"]
    ] == [
        ("supported", "scored", 1.0),
        ("unsupported", "scored", 0.0),
        ("abstention", "abstained", None),
        ("execution-error", "execution_error", None),
        ("missing-context", "missing_context", None),
        ("undefined", "undefined", None),
        ("judge-error", "judge_error", None),
    ]

    judge.reset_mock(side_effect=True, return_value=True)
    judge.return_value = float("nan")
    with pytest.raises(FileExistsError):
        await score_saved_faithfulness(tmp_path, output, settings, judge)
    judge.assert_not_awaited()

    second_output = tmp_path / "faithfulness-rescore.json"
    assert await score_saved_faithfulness(tmp_path, second_output, settings, judge) == 0
    assert loads(second_output.read_bytes())["mean"] is None
    assert loads(output.read_bytes()) == artifact

    cases_path = tmp_path / "cases.jsonl"
    rows = cases_path.read_text(encoding="utf-8").splitlines()
    cases_path.write_text("\n".join(reversed(rows)), encoding="utf-8")
    judge.reset_mock()
    with pytest.raises(ValueError, match="case IDs or order"):
        await score_saved_faithfulness(
            tmp_path, tmp_path / "invalid.json", settings, judge
        )
    judge.assert_not_awaited()
    cases_path.write_text("\n".join(rows) + "\n", encoding="utf-8")


async def test_reports_saved_scores_and_partial_fact_review(tmp_path: Path) -> None:
    """Generate an offline report and regenerate it after a reviewer adds judgments.

    Args:
        tmp_path:
            Directory for benchmark artifacts and the partial review.
    """
    _write_reviewed_run(tmp_path)
    score_saved_run(tmp_path)
    report = report_saved_run(tmp_path)
    draft = report.read_text(encoding="utf-8")
    assert "Faithfulness artifact not supplied." in draft
    assert "No judgments · 0/3 reviewed" in draft
    template = loads(draft.split("```json\n", 1)[1].split("\n```", 1)[0])
    template["cases"]["supported"] = {"1": "covered", "2": "not_covered"}
    review = tmp_path / "review.json"
    review.write_text(dumps(template), encoding="utf-8")
    faithfulness = tmp_path / "faithfulness.json"
    await score_saved_faithfulness(
        tmp_path,
        faithfulness,
        RagasJudgeSettings(model="stub-judge", ragas_version="stub-version"),
        AsyncMock(side_effect=[1.0, 0.0, float("nan"), FaithfulnessJudgeError()]),
    )
    command = Path(__file__).resolve().parents[2] / "scripts" / "report_evaluation.py"
    completed = run(
        [
            executable,
            str(command),
            "--run",
            str(tmp_path),
            "--faithfulness",
            str(faithfulness),
            "--review",
            str(review),
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    assert str(report) in completed.stdout
    summary = report.read_text(encoding="utf-8")
    assert tuple(
        line.removeprefix("### ")
        for line in summary.splitlines()
        if line.startswith("### ")
    ) == (
        "supported",
        "unsupported",
        "abstention",
        "execution-error",
        "missing-context",
        "undefined",
        "judge-error",
    )
    assert "| Faithfulness | 0.5 | 2 |" in summary
    assert "| Recall@3 | 1.0 | 6 |" in summary
    assert "stub-judge" in summary
    assert "subtotal: $0.00003 (1/7 cases" in summary
    assert "1/2 judged facts covered · 2/3 reviewed" in summary
    assert "2. **not covered**" in summary
    assert "3. **unreviewed**" in summary
    assert "No judgments · 0/3 reviewed" in summary
    assert "execution error (`provider_timeout`)" in summary
    assert "3 unavailable for review (no answer)" in summary
    assert "Faithfulness `judge_error`" in summary
    assert "Latency (ms) · total 12.50" in summary
    assert "query input 5 · generation input 20 · generation output 7" in summary
    assert "total 0.00003 · query 0.00001 · generation 0.00002" in summary


async def test_rejects_reviews_and_scores_that_do_not_match_the_run(
    tmp_path: Path,
) -> None:
    """Reject stale artifacts, unknown fact numbers, and reviews of failed answers.

    Args:
        tmp_path:
            Directory for the benchmark and modified artifacts.
    """
    _write_reviewed_run(tmp_path)
    scores = score_saved_run(tmp_path)
    report = report_saved_run(tmp_path)
    original = report.read_bytes()
    digests = load_saved_run(tmp_path).digests.model_dump()
    review = tmp_path / "review.json"

    for overrides, message in (
        ({"cases_sha256": "stale", "cases": {}}, "Review digests"),
        ({"cases": {"other-case": {"1": "covered"}}}, "case ID"),
        (
            {"cases": {"supported": {"4": "covered"}}},
            "invalid fact number",
        ),
        (
            {"cases": {"execution-error": {"1": "covered"}}},
            "no answer to review",
        ),
    ):
        review.write_text(dumps({**digests, **overrides}), encoding="utf-8")
        with pytest.raises(ValueError, match=message):
            report_saved_run(tmp_path, review=review)
        assert report.read_bytes() == original

    stale_scores = loads(scores.read_bytes())
    stale_scores["cases_sha256"] = "stale"
    scores.write_text(dumps(stale_scores), encoding="utf-8")
    with pytest.raises(ValueError, match="Score artifact digests"):
        report_saved_run(tmp_path)
    assert report.read_bytes() == original
