"""Verify Faithfulness scoring of saved benchmark artifacts."""

from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from json import loads
from pathlib import Path
from unittest.mock import AsyncMock, call

import pytest

from portfolio_rag.application import (
    AnswerExecution,
    AnswerMessageResult,
    AnswerStatus,
    EvidenceChunk,
    FaithfulnessJudgeError,
    IndexSpecification,
    RankedEvidence,
)
from portfolio_rag.composition import score_saved_faithfulness
from portfolio_rag.infrastructure.corpus import EvaluationDataset
from portfolio_rag.infrastructure.evaluation import (
    CaseRecord,
    Pricing,
    RagasJudgeSettings,
    RunManifest,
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
                    "expected_outcome": "abstain",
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
                generation=None,
                query_embedding_attempted=False,
                result=AnswerMessageResult(status=status, answer=answer, citations=())
                if answer
                else None,
                abstention_reason="model_abstained" if status == "abstained" else None,
                error_code=None if answer else "provider_timeout",
                retrieval_ms=0,
                generation_ms=0,
                total_ms=0,
            ),
            query_embedding_usd=None,
            generation_usd=None,
            total_usd=None,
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
