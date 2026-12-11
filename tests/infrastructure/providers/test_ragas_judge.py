"""Verify the Ragas judge's requests through the pinned OpenAI SDK."""

from json import dumps, loads
from math import isnan

import httpx
import pytest
from openai import AsyncOpenAI
from pydantic import SecretStr

from portfolio_rag.application import FaithfulnessJudgeError
from portfolio_rag.infrastructure.evaluation import RagasJudgeSettings
from portfolio_rag.infrastructure.providers import open_ragas_judge

pytestmark = [pytest.mark.anyio, pytest.mark.parametrize("anyio_backend", ["asyncio"])]


@pytest.mark.parametrize(
    ("status_code", "status", "outputs", "expected"),
    [
        (
            200,
            "completed",
            [
                {"statements": ["One claim is supported.", "Another is unsupported."]},
                {
                    "statements": [
                        {
                            "statement": "One claim is supported.",
                            "reason": "Present",
                            "verdict": 1,
                        },
                        {
                            "statement": "Another is unsupported.",
                            "reason": "Absent",
                            "verdict": 0,
                        },
                    ]
                },
            ],
            0.5,
        ),
        (200, "completed", [{"statements": []}], float("nan")),
        (200, "completed", [None], None),
        (200, "completed", [{"wrong_field": []}], None),
        (200, "incomplete", [{"statements": []}], None),
        (403, "failed", [None], None),
    ],
)
@pytest.mark.filterwarnings(
    "ignore:`langchain-community` is being sunset:DeprecationWarning"
)
async def test_judge_posts_only_to_responses(
    monkeypatch: pytest.MonkeyPatch,
    status_code: int,
    status: str,
    outputs: list[dict[str, object] | None],
    expected: float | None,
) -> None:
    """Verify request details, scores, and safe handling of unusable judge output.

    Args:
        monkeypatch:
            Replaces the client's network transport and disables Ragas telemetry.
        status_code:
            HTTP status for the simulated provider response.
        status:
            Responses API lifecycle status.
        outputs:
            One payload per request, with null representing a refusal.
        expected:
            Expected score, NaN for undefined, or null for a judge error.
    """
    requests: list[httpx.Request] = []
    payloads = iter(outputs)

    def respond(request: httpx.Request) -> httpx.Response:
        """Record a request and return the next provider payload.

        Args:
            request:
                Outbound SDK request intercepted by the mock transport.

        Returns:
            Structured response envelope or an HTTP error.
        """
        requests.append(request)
        payload = next(payloads)
        if status_code != 200:
            return httpx.Response(status_code, json={"error": {"message": "Denied"}})
        content = (
            {"type": "refusal", "refusal": "Declined"}
            if payload is None
            else {"type": "output_text", "text": dumps(payload), "annotations": []}
        )
        return httpx.Response(
            status_code,
            json={
                "status": status,
                "output": [{"type": "message", "content": [content]}],
            },
        )

    key = SecretStr("synthetic-judge-key")
    client = AsyncOpenAI(
        api_key=key.get_secret_value(),
        base_url="https://example.test/v1",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond)),
    )
    monkeypatch.setenv("RAGAS_DO_NOT_TRACK", "true")
    monkeypatch.setattr("openai.AsyncOpenAI", lambda **kwargs: client)
    settings = RagasJudgeSettings(
        model="gpt-5.4-mini-2026-03-17", max_output_tokens=2048
    )

    async with open_ragas_judge(settings, key) as judge:
        if expected is None:
            with pytest.raises(FaithfulnessJudgeError):
                await judge(
                    "What happened?", "Two claims.", ["One claim is supported."]
                )
        else:
            score = await judge(
                "What happened?", "Two claims.", ["One claim is supported."]
            )
            if isnan(expected):
                assert isnan(score)
            else:
                assert score == expected

    assert client.is_closed()
    assert [(request.method, request.url.path) for request in requests] == [
        ("POST", "/v1/responses")
    ] * len(outputs)
    for request, schema in zip(
        requests, ("StatementGeneratorOutput", "NLIStatementOutput"), strict=False
    ):
        body = loads(request.content)
        assert body["model"] == settings.model
        assert body["max_output_tokens"] == settings.max_output_tokens
        assert body["store"] is False
        assert body["text"]["format"]["name"] == schema
        assert body["text"]["format"]["strict"] is True
        assert {
            "max_tokens",
            "max_completion_tokens",
            "temperature",
            "top_p",
        }.isdisjoint(body)
