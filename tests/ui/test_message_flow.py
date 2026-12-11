"""Exercise Streamlit, HTTP transport, retrieval, and the Responses adapter."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from openai import AsyncOpenAI
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind, StatusCode
from streamlit.testing.v1 import AppTest

from portfolio_rag.application import (
    EvidenceChunk,
    IndexSpecification,
    QueryEmbedding,
    RankedEvidence,
)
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


@pytest.mark.parametrize(("status", "offers_reload"), [(401, True), (403, False)])
def test_streamlit_forwards_edge_credentials_and_offers_reload_on_401(
    status: int, offers_reload: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify the task-local request and recovery action for a signed-in tab.

    Args:
        status:
            HTTP status returned by the backend.
        offers_reload:
            Whether the UI should link to a fresh browser navigation.
        monkeypatch:
            Fixture that supplies synthetic handshake headers and the API transport.
    """
    headers = {
        "X-Amzn-Oidc-Data": "synthetic-assertion",
        "X-Amzn-Oidc-AccessToken": "synthetic-access-token",
        "Cookie": "AWSELBAuthSessionCookie=synthetic-cookie",
    }
    monkeypatch.setattr("streamlit.context", SimpleNamespace(headers=headers))
    backend = Mock(return_value=httpx.Response(status))
    client = PortfolioApiClient(UiSettings(), transport=httpx.MockTransport(backend))
    monkeypatch.setattr(
        "portfolio_rag.ui.PortfolioApiClient", Mock(return_value=client)
    )
    ui = AppTest.from_file(str(_UI)).run()

    ui.chat_input[0].set_value("What can I review?").run()

    backend.assert_called_once()
    (request,) = backend.call_args.args
    assert str(request.url) == "http://127.0.0.1:8000/v1/messages"
    assert request.headers["X-Amzn-Oidc-Data"] == headers["X-Amzn-Oidc-Data"]
    assert (
        request.headers["X-Amzn-Oidc-AccessToken"] == headers["X-Amzn-Oidc-AccessToken"]
    )
    assert "Cookie" not in request.headers
    assert not ui.exception
    links = [element.proto.body for element in ui.get("html")]
    assert '<a href="/auth/logout" target="_self">Sign out</a>' in links
    assert ('<a href="/" target="_self">Reload the page</a>' in links) is offers_reload
    assert ui.caption[0].value == f"Request ID: {request.headers['X-Correlation-ID']}"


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
        ("empty", 200, None),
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
    """Exercise the message flow, trace lineage, and metrics using synthetic data.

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
        rank=AsyncMock(return_value=() if scenario == "empty" else evidence),
    )
    vector = [1.0] + [0.0] * 1535
    embedder = Mock(
        model_id="fake",
        embed_query=AsyncMock(return_value=QueryEmbedding(vector=vector)),
    )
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
    span_exporter = InMemorySpanExporter()
    trace_provider = TracerProvider(shutdown_on_exit=False)
    trace_provider.add_span_processor(SimpleSpanProcessor(span_exporter))
    with monkeypatch.context() as environment:
        environment.setenv(
            "PORTFOLIO_RAG_TRACE_ENDPOINT", "http://localhost:6006/v1/traces"
        )
        environment.setenv("PORTFOLIO_RAG_API_METRICS_ENABLED", "true")
        environment.setattr(
            "portfolio_rag.composition.api.create_trace_provider",
            Mock(return_value=trace_provider),
        )
        app = create_app(readiness_probe=Mock(), answer_message_service=answer)
    responses: list[httpx.Response] = []
    scrapes: list[str] = []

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
            response = await backend.request(
                request.method,
                request.url,
                headers=request.headers,
                content=request.content,
            )
            scrape = await backend.get("http://testserver/metrics")
            scrape.raise_for_status()
            scrapes.append(scrape.text)
            return response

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

    client = PortfolioApiClient(
        UiSettings(),
        transport=httpx.MockTransport(_forward),
        tracer=trace_provider.get_tracer("test-ui"),
    )
    monkeypatch.setattr(
        "portfolio_rag.ui.PortfolioApiClient", Mock(return_value=client)
    )
    ui = AppTest.from_file(str(_UI)).run()
    ui.chat_input[0].set_value("How are accepted changes stored?").run()
    (response,) = responses
    (scrape,) = scrapes
    spans = {span.name: span for span in span_exporter.get_finished_spans()}
    trace_provider.shutdown()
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
    server, client_span = spans["POST /v1/messages"], spans["submit message"]
    retrieval_span = spans["retrieve evidence"]
    assert server.kind == SpanKind.SERVER and client_span.kind == SpanKind.CLIENT
    assert server.parent is not None and client_span.context is not None
    assert server.parent.span_id == client_span.context.span_id
    assert server.context is not None and retrieval_span.parent is not None
    assert retrieval_span.parent.span_id == server.context.span_id
    assert completed["trace_id"] == f"{server.context.trace_id:032x}"
    assert server.attributes is not None and client_span.attributes is not None
    assert server.attributes["correlation_id"] == correlation_id
    assert client_span.attributes["outcome"] == (
        "success" if http_status == 200 else "failure"
    )
    assert server.status.status_code == (
        StatusCode.UNSET if http_status == 200 else StatusCode.ERROR
    )
    assert retrieval_span.attributes is not None
    assert retrieval_span.attributes["outcome"] == {
        "no_index": "failure",
        "empty": "empty",
    }.get(scenario, "success")
    assert all(not span.events and span.end_time is not None for span in spans.values())
    assert "backend_request_completed" not in logs
    assert "retrieval_completed" not in logs
    assert (
        f'portfolio_rag_message_requests_total{{status_class="{http_status // 100}xx"}} 1.0'
        in scrape
    )
    assert "portfolio_rag_message_request_duration_seconds_count 1.0" in scrape
    timeout_count = float(scenario == "provider_timeout")
    assert f"portfolio_rag_provider_timeouts_total {timeout_count}" in scrape
    exported = "".join(span.to_json() for span in spans.values()) + scrape
    for private_value in (
        _EXCERPT,
        "How are accepted changes stored?",
        "private",
        "synthetic-key",
        _ORIGIN,
    ):
        assert private_value not in exported

    if scenario == "no_index":
        embedder.embed_query.assert_not_awaited()
        provider.assert_not_called()
    elif scenario == "empty":
        embedder.embed_query.assert_awaited_once()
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
            assert spans["generate answer"].attributes is not None
            assert spans["generate answer"].attributes["llm.token_count.prompt"] == 235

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
    elif scenario in {"abstained", "empty"}:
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
