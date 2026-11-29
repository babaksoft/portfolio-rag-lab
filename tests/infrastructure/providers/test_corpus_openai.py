"""Exercise corpus provider requests and budget accounting with mock HTTP responses."""

import json
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
from openai import OpenAI

from portfolio_rag.infrastructure.db import DbCorpusBudget
from portfolio_rag.infrastructure.providers import (
    MAX_OUTPUT_TOKENS,
    MINI_MODEL,
    SOL_MODEL,
    CorpusModel,
    OpenAICorpusGenerator,
)


def _mock_client(
    requests: list[tuple[str, dict[str, object]]], response_status: int
) -> OpenAI:
    """Create a client with predictable token counts and a configurable outcome.

    Args:
        requests:
            List that records each request path and decoded body.
        response_status:
            HTTP status to use for inference responses.

    Returns:
        OpenAI client configured with a mock HTTP transport.
    """

    def respond(request: httpx.Request) -> httpx.Response:
        """Record the request and return the synthetic count or inference response.

        Args:
            request:
                Provider request whose path and payload are recorded.

        Returns:
            Synthetic token count or inference response based on the request path.
        """
        body = json.loads(request.content)
        requests.append((request.url.path, body))
        if request.url.path.endswith("input_tokens"):
            return httpx.Response(200, json={"input_tokens": 231})
        if response_status != 200:
            return httpx.Response(
                response_status, json={"error": {"message": "synthetic"}}
            )
        return httpx.Response(
            200,
            json={
                "model": body["model"],
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": "summary"}],
                    }
                ],
                "usage": {"input_tokens": 231, "output_tokens": 11},
            },
        )

    return OpenAI(
        api_key="test-key",
        http_client=httpx.Client(transport=httpx.MockTransport(respond)),
    )


@pytest.mark.parametrize(
    ("model", "reasoning", "expected_cost"),
    [
        (MINI_MODEL, "low", Decimal("0.00022275")),
        (SOL_MODEL, "medium", Decimal("0.000572")),
    ],
)
def test_successful_usage_replaces_worst_case_reservation(
    tmp_path: Path, model: CorpusModel, reasoning: str, expected_cost: Decimal
) -> None:
    """Settle two requests at the configured rates and verify the exact remaining budget.

    Args:
        tmp_path:
            Directory for an isolated SQLite ledger.
        model:
            Model identifier to submit for inference.
        reasoning:
            Expected reasoning effort in the inference payload.
        expected_cost:
            Expected settled cost of one inference in US dollars.
    """
    requests: list[tuple[str, dict[str, object]]] = []
    budget = DbCorpusBudget(tmp_path / "spend.sqlite")
    budget.reserve(Decimal("1.90"), pilot=True)
    with _mock_client(requests, 200) as client:
        generator = OpenAICorpusGenerator(client, model, budget, pilot=True)
        input_tokens = generator.count_input_tokens("JSON format", "pinned files")
        response = generator.generate(
            "JSON format", "pinned files", input_tokens=input_tokens
        )
        generator.generate("JSON format", "pinned files", input_tokens=input_tokens)
    budget.reserve(Decimal("0.10") - 2 * expected_cost, pilot=True)
    with pytest.raises(ValueError, match="would be exceeded"):
        budget.reserve(Decimal("0.000000001"), pilot=True)

    count, create = requests[:2]
    assert count[0].endswith("input_tokens")
    assert count[1]["truncation"] == create[1]["truncation"] == "disabled"
    assert count[1]["input"] == create[1]["input"]
    assert count[1]["instructions"] == create[1]["instructions"]
    assert create[1]["max_output_tokens"] == MAX_OUTPUT_TOKENS
    assert create[1]["reasoning"] == {"effort": reasoning}
    assert create[1]["store"] is False
    assert response.input_tokens == 231
    assert response.output_tokens == 11


def test_failed_request_keeps_reservation_and_prevents_a_second_inference(
    tmp_path: Path,
) -> None:
    """Keep an unknown charge and reject an inference that exceeds the pilot limit.

    Args:
        tmp_path:
            Directory for the ledger shared by the two generation attempts.
    """
    requests: list[tuple[str, dict[str, object]]] = []
    ledger = tmp_path / "spend.sqlite"
    budget = DbCorpusBudget(ledger)
    budget.reserve(Decimal("1.90"), pilot=True)
    with _mock_client(requests, 500) as client:
        generator = OpenAICorpusGenerator(client, SOL_MODEL, budget, pilot=True)
        input_tokens = generator.count_input_tokens("JSON format", "pinned files")
        with pytest.raises(ValueError, match="reservation was kept"):
            generator.generate("JSON format", "pinned files", input_tokens=input_tokens)
        next_run = OpenAICorpusGenerator(
            client, SOL_MODEL, DbCorpusBudget(ledger), pilot=True
        )
        with pytest.raises(ValueError, match="would be exceeded"):
            next_run.generate("JSON format", "pinned files", input_tokens=input_tokens)

    assert sum(path.endswith("/responses") for path, _ in requests) == 1


def test_count_failure_reports_only_safe_provider_details(tmp_path: Path) -> None:
    """Expose the counting status and identifiers without leaking the response body.

    Args:
        tmp_path:
            Directory checked for an unexpectedly created budget ledger.
    """

    def respond(request: httpx.Request) -> httpx.Response:
        """Return a synthetic rate limit with sensitive text in the body.

        Args:
            request:
                Token count request received by the mock transport.

        Returns:
            HTTP 429 response with synthetic diagnostic fields and private text.
        """
        return httpx.Response(
            429,
            headers={"x-request-id": "req_count"},
            json={
                "error": {
                    "message": "sensitive response text",
                    "code": "rate_limit_exceeded",
                }
            },
        )

    ledger = tmp_path / "spend.sqlite"
    with OpenAI(
        api_key="test-key",
        http_client=httpx.Client(transport=httpx.MockTransport(respond)),
    ) as client:
        generator = OpenAICorpusGenerator(
            client, SOL_MODEL, DbCorpusBudget(ledger), pilot=False
        )
        with pytest.raises(ValueError) as failure:
            generator.count_input_tokens("JSON format", "pinned files")

    assert str(failure.value) == (
        "OpenAI could not count the request input "
        "(RateLimitError, HTTP 429, code=rate_limit_exceeded, request_id=req_count)"
    )
    assert failure.value.__suppress_context__
    assert not ledger.exists()


def test_total_allowance_includes_pilot_spend(tmp_path: Path) -> None:
    """Count prior pilot charges in an existing ledger against the total limit.

    Args:
        tmp_path:
            Directory for a ledger preloaded with a prior pilot charge.
    """
    ledger = tmp_path / "spend.sqlite"
    with closing(sqlite3.connect(ledger)) as connection, connection:
        connection.execute(
            "CREATE TABLE charges (attempt TEXT PRIMARY KEY, pilot INTEGER NOT NULL, cost INTEGER NOT NULL)"
        )
        connection.execute(
            "INSERT INTO charges VALUES (?, ?, ?)", ("prior-pilot", True, 2_000_000_000)
        )
    budget = DbCorpusBudget(ledger)
    budget.reserve(Decimal("8.00"), pilot=False)

    with pytest.raises(ValueError, match="would be exceeded"):
        budget.reserve(Decimal("0.000000001"), pilot=False)
