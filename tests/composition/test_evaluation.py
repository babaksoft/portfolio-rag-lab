"""Verify the persisted benchmark through a credential-free answer path."""

from datetime import date
from decimal import Decimal
from functools import partial
from hashlib import sha256
from pathlib import Path
from unittest.mock import AsyncMock, Mock, call

import pytest

from portfolio_rag.application import (
    AnswerError,
    EvidenceChunk,
    GeneratedAnswer,
    GenerationAttempt,
    IndexSpecification,
    ProposedAnswer,
    ProposedClaim,
    QueryEmbedding,
    RankedEvidence,
)
from portfolio_rag.composition import EvaluationInputError, run_local_evaluation
from portfolio_rag.infrastructure.corpus import load_corpus, load_evaluation_cases
from portfolio_rag.infrastructure.evaluation import CaseRecord, Pricing, RunManifest

_ROOT = Path(__file__).resolve().parents[2]
_SEED = _ROOT / "data" / "portfolio" / "seed-v1"

pytestmark = [pytest.mark.anyio, pytest.mark.parametrize("anyio_backend", ["asyncio"])]


@pytest.mark.parametrize("mismatch", [False, True])
async def test_saves_pinned_benchmark_run(tmp_path: Path, mismatch: bool) -> None:
    """Check run artifacts, continuation after failure, and mismatch preflight.

    Args:
        tmp_path:
            Temporary destination for benchmark files.
        mismatch:
            Whether the requested build points to a different corpus.
    """
    corpus_dir = _SEED / "corpus"
    dataset_path = _SEED / "evaluation.json"
    corpus = load_corpus(corpus_dir)
    dataset = load_evaluation_cases(dataset_path, corpus)
    index = IndexSpecification(
        corpus_version="a" * 64 if mismatch else corpus.version,
        chunking_revision="fixture",
        embedding_model="fake/embed",
    )
    pricing = Pricing(
        as_of=date(2026, 12, 9),
        source="Synthetic rates for tests",
        embedding_model="fake/embed",
        generation_model="fake-answer",
        embedding_input=Decimal(2),
        generation_input=Decimal(3),
        generation_output=Decimal(4),
    )
    evidence = RankedEvidence(
        chunk=EvidenceChunk(
            source_id="genai-template-flat-corpus",
            origin_url="https://example.com/fixture",
            start_line=13,
            end_line=19,
            text="The manifest preserves provenance.",
        ),
        distance=0.1,
    )
    vector = [1.0] + [0.0] * 1535
    repository = Mock(
        find_index=AsyncMock(return_value=index),
        rank=AsyncMock(side_effect=[(evidence,), ()]),
    )
    embedder = Mock(
        model_id="fake/embed",
        embed_query=AsyncMock(
            side_effect=[
                AnswerError("provider_timeout"),
                QueryEmbedding(vector=vector, input_tokens=10),
                QueryEmbedding(vector=vector),
            ]
        ),
    )
    generator = Mock(
        generate=AsyncMock(
            return_value=GeneratedAnswer(
                proposal=ProposedAnswer(
                    status="answered",
                    claims=(
                        ProposedClaim(
                            text="The manifest tracks provenance.", chunk_ids=(1,)
                        ),
                    ),
                ),
                attempt=GenerationAttempt(
                    excerpt_count=1,
                    requested_model="fake-answer",
                    returned_model="fake-answer",
                    input_tokens=20,
                    output_tokens=5,
                ),
            )
        )
    )
    output = tmp_path / "run"
    run = partial(
        run_local_evaluation,
        corpus_dir=corpus_dir,
        dataset_path=dataset_path,
        index_id=index.index_id,
        output_dir=output,
        pricing=pricing,
        repository=repository,
        embedder=embedder,
        generator=generator,
        generation_model="fake-answer",
        checkout=_ROOT,
    )
    if mismatch:
        with pytest.raises(
            EvaluationInputError, match="does not match the benchmark corpus"
        ):
            await run()
        assert not output.exists()
        embedder.embed_query.assert_not_awaited()
        generator.generate.assert_not_awaited()
        return

    assert await run() == 1
    manifest = RunManifest.model_validate_json((output / "manifest.json").read_bytes())
    dataset_bytes = dataset_path.read_bytes()
    assert (output / "evaluation.json").read_bytes() == dataset_bytes
    assert manifest.dataset_sha256 == sha256(dataset_bytes).hexdigest()
    assert manifest.index_id == index.index_id
    assert manifest.index == index
    assert manifest.pricing == pricing
    assert manifest.state == "complete"
    assert manifest.case_count == 3
    assert manifest.execution_errors == 1
    assert repository.find_index.await_args_list == [call(index.index_id)] * 4
    failed, answered, abstained = [
        CaseRecord.model_validate_json(line)
        for line in (output / "cases.jsonl").read_text().splitlines()
    ]
    assert [row.case_id for row in (failed, answered, abstained)] == [
        case.case_id for case in dataset.cases
    ]
    assert failed.execution.error_code == "provider_timeout"
    assert failed.query_embedding_usd is None
    assert failed.generation_usd == 0
    assert failed.total_usd is None
    assert answered.execution.sent_evidence == (evidence,)
    assert answered.execution.query_embedding_input_tokens == 10
    assert answered.execution.result is not None
    assert answered.execution.result.citations[0].text == evidence.chunk.text
    assert answered.query_embedding_usd == Decimal("0.00002")
    assert answered.generation_usd == Decimal("0.00008")
    assert answered.total_usd == Decimal("0.00010")
    assert abstained.execution.abstention_reason == "no_hits"
    assert abstained.query_embedding_usd is None
    assert abstained.generation_usd == 0
    assert abstained.total_usd is None
