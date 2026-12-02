"""Exercise Streamlit, HTTP transport, retrieval, and the Responses adapter."""

import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from openai import AsyncOpenAI
from streamlit.testing.v1 import AppTest

from portfolio_rag.application import EvidenceChunk, IndexSpecification, RankedEvidence
from portfolio_rag.application.services import (
    AnswerMessageService,
    RetrieveEvidenceService,
)
from portfolio_rag.composition import create_app
from portfolio_rag.infrastructure.providers.answers import OpenAIAnswerGenerator
from portfolio_rag.ui import PortfolioApiClient, UiSettings

_UI = Path(__file__).resolve().parents[2] / "src/portfolio_rag/ui/app.py"
_MODEL = "gpt-5.4-mini-2026-03-17"
_EXCERPT = "Accepted changes are stored as replayable events."
_ORIGIN = "https://example.com/example/tree/" + "a" * 40


def _provider_response(scenario: str) -> httpx.Response:
    """Build an OpenAI response for the given fixture scenario.

    Args:
        scenario:
            Answer, abstention, malformed proposal, or a simulated provider failure.

    Returns:
        Mock HTTP response in the Responses API format.
    """
    if scenario == "provider_failure":
        return httpx.Response(
            503, json={"error": {"message": "private provider detail"}}
        )
    status = "abstained" if scenario == "abstained" else "answered"
    citation_id = 2 if scenario == "invalid_citation" else 1
    claims = (
        [{"text": _EXCERPT, "chunk_ids": [citation_id]}] if status == "answered" else []
    )
    output = (
        "private malformed output"
        if scenario == "malformed"
        else json.dumps({"status": status, "claims": claims})
    )
    return httpx.Response(
        200,
        json={
            "id": "resp_test",
            "model": _MODEL,
            "object": "response",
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
    ("scenario", "http_status", "error_code"),
    [
        ("answered", 200, None),
        ("abstained", 200, None),
        ("invalid_citation", 502, "invalid_answer"),
        ("malformed", 502, "invalid_answer"),
        ("provider_failure", 503, "provider_unavailable"),
        ("provider_timeout", 504, "provider_timeout"),
        ("no_index", 503, "index_unavailable"),
    ],
)
def test_streamlit_message_flow(
    scenario: str,
    http_status: int,
    error_code: str | None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exercise UI-to-API behavior and keep provider diagnostics out of errors.

    Args:
        scenario:
            Fixture that determines the provider or retrieval outcome.
        http_status:
            Expected API HTTP status.
        error_code:
            Expected API error category for failed requests.
        monkeypatch:
            Fixture that substitutes the in-process backend transport.
        capsys:
            Fixture used to inspect structured operational records.
    """
    index = IndexSpecification(
        corpus_version="a" * 64, embedding_model="fake", chunking_revision="test"
    )
    chunk = EvidenceChunk(
        source_id="characters",
        origin_url=_ORIGIN,
        start_line=4,
        end_line=7,
        text=_EXCERPT,
    )
    evidence = (
        RankedEvidence(chunk=chunk, distance=0.1),
        RankedEvidence(
            chunk=chunk.model_copy(update={"text": "é" * 4100}), distance=0.2
        ),
    )
    repository = Mock(
        find_index=AsyncMock(return_value=None if scenario == "no_index" else index),
        rank=AsyncMock(return_value=evidence),
    )
    vector = [1.0] + [0.0] * 1535
    embedder = Mock(model_id="fake", embed_query=AsyncMock(return_value=vector))
    provider = Mock(return_value=_provider_response(scenario))
    if scenario == "provider_timeout":
        provider.side_effect = httpx.ReadTimeout("private provider timeout")
    openai = AsyncOpenAI(
        api_key="synthetic-key",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(provider)),
    )
    answer = AnswerMessageService(
        RetrieveEvidenceService(repository, embedder), OpenAIAnswerGenerator(openai)
    )
    app = create_app(readiness_probe=Mock(), answer_message_service=answer)
    responses: list[httpx.Response] = []

    async def _send(request: httpx.Request) -> httpx.Response:
        """Send a UI request to the in-process API.

        Args:
            request:
                HTTP request built by the production UI client.

        Returns:
            Response from the API.
        """
        async with (
            openai,
            httpx.AsyncClient(transport=httpx.ASGITransport(app=app)) as backend,
        ):
            return await backend.request(
                request.method,
                request.url,
                headers=request.headers,
                content=request.content,
            )

    def _forward(request: httpx.Request) -> httpx.Response:
        """Bridge the synchronous UI transport to the API's async transport.

        Args:
            request:
                HTTP request built by the production UI client.

        Returns:
            Response from the API.
        """
        response = asyncio.run(_send(request))
        responses.append(response)
        return httpx.Response(
            response.status_code, headers=response.headers, content=response.content
        )

    client = PortfolioApiClient(UiSettings(), transport=httpx.MockTransport(_forward))
    monkeypatch.setattr(
        "portfolio_rag.ui.PortfolioApiClient", Mock(return_value=client)
    )
    ui = AppTest.from_file(str(_UI)).run()
    ui.chat_input[0].set_value("How are accepted changes stored?").run()
    (response,) = responses
    correlation_id = response.request.headers["X-Correlation-ID"]

    # Inspect the actual response consumed by the UI without issuing a second message.
    logs = capsys.readouterr().err
    records = [json.loads(line) for line in logs.splitlines() if line.startswith("{")]
    completed = next(
        record
        for record in records
        if record["event"] == "request_completed"
        and record.get("correlation_id") == correlation_id
    )
    assert completed["http_status"] == http_status
    assert response.status_code == http_status
    assert response.headers["X-Correlation-ID"] == correlation_id
    assert response.json()["correlation_id"] == correlation_id
    assert not ui.exception
    repository.find_index.assert_awaited_once_with(None)

    if scenario == "no_index":
        embedder.embed_query.assert_not_awaited()
        provider.assert_not_called()
    else:
        embedder.embed_query.assert_awaited_once_with(
            "How are accepted changes stored?"
        )
        repository.rank.assert_awaited_once_with(index.index_id, vector, 5)
        provider.assert_called_once()
        job = json.loads(provider.call_args.args[0].content)
        assert job["model"] == _MODEL
        assert job["reasoning"] == {"effort": "low"}
        assert job["max_output_tokens"] == 1024
        assert job["store"] is False
        assert job["text"]["format"]["strict"] is True
        assert json.loads(job["input"])["excerpts"] == [
            {"chunk_id": 1, "text": _EXCERPT}
        ]
        generation = next(
            record for record in records if record["event"] == "generation_completed"
        )
        assert generation["correlation_id"] == correlation_id
        assert generation["duration_ms"] >= 0
        assert generation["requested_model"] == _MODEL
        if scenario not in {"provider_failure", "provider_timeout"}:
            assert generation["returned_model"] == _MODEL
            assert generation["input_tokens"] == 235
            assert generation["output_tokens"] == 28

    if error_code is not None:
        assert response.json()["code"] == error_code
        assert "private" not in response.text
        failure = next(
            record for record in records if record["event"] == "message_failed"
        )
        assert failure["error_code"] == error_code
        assert f"Request ID: {correlation_id}" in [item.value for item in ui.caption]
        assert (
            ui.error[0].value
            == "The assistant could not process that request. Please try again."
        )
        assert "private" not in logs
        assert not ui.expander
    elif scenario == "abstained":
        assert "enough evidence" in ui.info[0].value
        assert not ui.expander
    else:
        assert ui.text[0].value == f"{_EXCERPT} [1]"
        citation = ui.expander[0]
        assert citation.label == "[1] characters"
        assert citation.text[0].value == _EXCERPT
        assert "Markdown lines 4 to 7 (inclusive)" in citation.caption[0].value
        assert index.corpus_version in citation.caption[0].value
        link = citation.get("link_button")[0].proto
        assert link.label == "Upstream provenance"
        assert link.url == _ORIGIN
