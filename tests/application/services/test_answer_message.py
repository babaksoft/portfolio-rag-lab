"""Check citation resolution against the received evidence prefix."""

import json
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from openai import AsyncOpenAI

from portfolio_rag.application import (
    AnswerError,
    AnswerExecution,
    EvidenceChunk,
    GeneratedAnswer,
    GenerationAttempt,
    IndexSpecification,
    ProposedAnswer,
    ProposedClaim,
    QueryEmbedding,
    RankedEvidence,
    RetrievalConfiguration,
    RetrievalResult,
)
from portfolio_rag.application.services import (
    AnswerMessageService,
    RetrieveEvidenceService,
)
from portfolio_rag.infrastructure.providers.answers import OpenAIAnswerGenerator

pytestmark = [pytest.mark.anyio, pytest.mark.parametrize("anyio_backend", ["asyncio"])]

_MODEL = "gpt-5.4-mini-2026-03-17"


@pytest.mark.parametrize(
    ("text", "chunk_ids"),
    [("Claim", ()), ("Claim", (0,)), ("Claim", (2,)), ("Claim [9]", (1,))],
)
async def test_rejects_missing_or_unsent_citations(
    text: str, chunk_ids: tuple[int, ...]
) -> None:
    """Reject missing citations and citations to pruned or unknown evidence.

    Args:
        text:
            Proposed passage, possibly containing an untrusted inline citation.
        chunk_ids:
            IDs suggested by the generator for a single claim.
    """
    index = IndexSpecification(
        corpus_version="a" * 64, chunking_revision="test", embedding_model="fake"
    )
    excerpt = EvidenceChunk(
        source_id="portfolio",
        origin_url="https://example.com/commit",
        start_line=2,
        end_line=3,
        text="Retrieved excerpt",
    )
    ranked = RankedEvidence(chunk=excerpt, distance=0.1)
    retrieval = Mock(
        configuration=RetrievalConfiguration(),
        execute=AsyncMock(
            return_value=RetrievalResult(index=index, evidence=(ranked, ranked))
        ),
    )
    proposal = GeneratedAnswer(
        proposal=ProposedAnswer(
            status="answered",
            claims=(ProposedClaim(text=text, chunk_ids=chunk_ids),),
        ),
        attempt=GenerationAttempt(excerpt_count=1, requested_model="fake"),
    )
    generator = Mock(generate=AsyncMock(return_value=proposal))
    service = AnswerMessageService(retrieval, generator)

    with pytest.raises(AnswerError) as error:
        await service.execute("question")

    assert error.value.code == "invalid_answer"
    retrieval.execute.assert_awaited_once_with("question")
    generator.generate.assert_awaited_once_with(
        "question", (excerpt.text, excerpt.text)
    )


def _generation_response(scenario: str) -> httpx.Response:
    """Build a synthetic response, including usage even on a malformed answer.

    Args:
        scenario:
            Fixture deciding the provider response.

    Returns:
        An HTTP response for the OpenAI transport.
    """
    if scenario == "generation_failure":
        return httpx.Response(503, json={"error": {"message": "private diagnostics"}})
    if scenario == "model_abstained":
        output = json.dumps({"status": "abstained", "claims": []})
    elif scenario == "invalid_answer":
        output = "private malformed output"
    else:
        chunk_id = 2 if scenario == "unsent_citation" else 1
        output = json.dumps(
            {
                "status": "answered",
                "claims": [{"text": "Claim", "chunk_ids": [chunk_id]}],
            }
        )
    return httpx.Response(
        200,
        json={
            "model": _MODEL,
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "content": [{"type": "output_text", "text": output}],
                }
            ],
            "usage": {"input_tokens": 235, "output_tokens": 28, "total_tokens": 263},
        },
    )


@pytest.mark.parametrize(
    ("scenario", "error_code", "abstention_reason"),
    [
        ("answered", None, None),
        ("no_hits", None, "no_hits"),
        ("no_excerpt_fit", None, "no_excerpt_fit"),
        ("model_abstained", None, "model_abstained"),
        ("no_index", "index_unavailable", None),
        ("embedding_failure", "provider_timeout", None),
        ("generation_failure", "provider_unavailable", None),
        ("invalid_answer", "invalid_answer", None),
        ("unsent_citation", "invalid_answer", None),
    ],
)
async def test_captures_answer_execution(
    scenario: str, error_code: str | None, abstention_reason: str | None
) -> None:
    """Capture ranked and submitted evidence through the normal answer path.

    Args:
        scenario:
            Fixture deciding the retrieval or generation behavior.
        error_code:
            Expected safe error category for a failed execution.
        abstention_reason:
            Expected reason for an abstained execution.
    """
    index = IndexSpecification(
        corpus_version="a" * 64, chunking_revision="test", embedding_model="fake"
    )
    excerpt = EvidenceChunk(
        source_id="portfolio",
        origin_url="https://example.com/commit",
        start_line=2,
        end_line=3,
        text="First excerpt with café",
    )
    oversized = excerpt.model_copy(update={"text": "é" * 4100})
    evidence: tuple[RankedEvidence, ...] = (
        RankedEvidence(chunk=excerpt, distance=0.1),
        RankedEvidence(chunk=oversized, distance=0.2),
    )
    if scenario == "no_excerpt_fit":
        evidence = (RankedEvidence(chunk=oversized, distance=0.1),)
    if scenario == "no_hits":
        evidence = ()
    repository = Mock(
        find_index=AsyncMock(return_value=None if scenario == "no_index" else index),
        rank=AsyncMock(return_value=evidence),
    )
    embed_query = AsyncMock(
        return_value=QueryEmbedding(vector=[1.0] + [0.0] * 1535, input_tokens=8)
    )
    if scenario == "embedding_failure":
        embed_query.side_effect = AnswerError("provider_timeout")
    embedder = Mock(model_id="fake", embed_query=embed_query)
    provider = Mock(return_value=_generation_response(scenario))
    captures: list[AnswerExecution] = []
    async with AsyncOpenAI(
        api_key="synthetic-key",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(provider)),
    ) as client:
        service = AnswerMessageService(
            RetrieveEvidenceService(repository, embedder), OpenAIAnswerGenerator(client)
        )
        if error_code is None:
            result = await service.execute("question", capture=captures.append)
        else:
            result = None
            with pytest.raises(AnswerError) as error:
                await service.execute("question", capture=captures.append)
            assert error.value.code == error_code

    (capture,) = captures
    assert capture.index == (None if scenario == "no_index" else index)
    assert capture.top_k == 5
    assert capture.retrieval_configuration == RetrievalConfiguration()
    if scenario == "unsent_citation":
        assert capture.proposal == ProposedAnswer(
            status="answered", claims=(ProposedClaim(text="Claim", chunk_ids=(2,)),)
        )
    if scenario in {"invalid_answer", "no_excerpt_fit", "no_hits", "no_index"}:
        assert capture.proposal is None
    assert capture.ranked_evidence == (
        None if scenario in {"no_index", "embedding_failure"} else evidence
    )
    assert capture.query_embedding_attempted is (scenario != "no_index")
    assert capture.query_embedding_input_tokens == (
        None if scenario in {"no_index", "embedding_failure"} else 8
    )
    assert capture.result == result
    assert capture.abstention_reason == abstention_reason
    assert capture.error_code == error_code
    assert capture.total_ms >= capture.retrieval_ms >= 0
    if scenario in {"no_hits", "no_index", "embedding_failure"}:
        assert capture.generation is None
        assert capture.generation_ms is None
        assert capture.sent_evidence == ()
        provider.assert_not_called()
        return

    assert capture.generation_ms is not None
    assert capture.total_ms >= capture.generation_ms >= 0
    assert capture.generation is not None
    assert capture.generation.requested_model == _MODEL
    if scenario == "no_excerpt_fit":
        provider.assert_not_called()
        assert capture.sent_evidence == ()
        assert capture.generation.excerpt_count == 0
    else:
        provider.assert_called_once()
        (request,) = provider.call_args.args
        payload = json.loads(json.loads(request.content)["input"])
        assert capture.sent_evidence == evidence[:1]
        assert capture.sent_evidence is not None
        assert payload["excerpts"] == [
            {"chunk_id": 1, "text": capture.sent_evidence[0].chunk.text}
        ]
        assert capture.generation.excerpt_count == 1
    usage_available = scenario not in {"no_excerpt_fit", "generation_failure"}
    assert capture.generation.returned_model == (_MODEL if usage_available else None)
    assert capture.generation.input_tokens == (235 if usage_available else None)
    assert capture.generation.output_tokens == (28 if usage_available else None)
    if scenario == "answered":
        assert result is not None
        assert result.answer == "Claim [1]"
        (citation,) = result.citations
        assert (citation.chunk_id, citation.text, citation.start_line) == (
            1,
            excerpt.text,
            2,
        )
