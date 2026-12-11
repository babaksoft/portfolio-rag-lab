"""Check the baseline OpenAI adapter without making provider calls."""

import json
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from openai import AsyncOpenAI
from pydantic import SecretStr

from portfolio_rag.application import EMBEDDING_DIMENSIONS, QueryEmbedding
from portfolio_rag.infrastructure.providers.embeddings import OpenAIEmbedder


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
@pytest.mark.parametrize("tokens", [7, None])
async def test_embedder_uses_one_openai_model_for_documents_and_queries(
    monkeypatch: pytest.MonkeyPatch, tokens: int | None
) -> None:
    """Verify model parity, normalized query input, and optional usage.

    Args:
        monkeypatch:
            Fixture for replacing the LlamaIndex OpenAI integration.
        tokens:
            Input tokens to include in the synthetic provider response, if any.
    """
    documents = [[1.0], [2.0]]
    query = [3.0]
    batch = AsyncMock(return_value=documents)
    integration = Mock(return_value=Mock(aget_text_embedding_batch=batch))
    monkeypatch.setattr(
        "portfolio_rag.infrastructure.providers.embeddings.openai.OpenAIEmbedding",
        integration,
    )
    response = {
        "data": [{"embedding": query, "index": 0, "object": "embedding"}],
        "model": "text-embedding-3-small",
        "object": "list",
        "usage": {"prompt_tokens": tokens, "total_tokens": tokens} if tokens else None,
    }
    provider = Mock(return_value=httpx.Response(200, json=response))
    async with AsyncOpenAI(
        api_key="synthetic-key",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(provider)),
    ) as client:
        embedder = OpenAIEmbedder(SecretStr("synthetic-key"), query_client=client)
        assert await embedder.embed_documents(["one", "two"]) == documents
        assert await embedder.embed_query("first\nsecond") == QueryEmbedding(
            vector=query, input_tokens=tokens
        )

    assert embedder.model_id == "openai/text-embedding-3-small"
    integration.assert_called_once_with(
        api_key="synthetic-key",
        model="text-embedding-3-small",
        dimensions=EMBEDDING_DIMENSIONS,
        embed_batch_size=32,
        timeout=15.0,
        async_http_client=None,
        max_retries=0,
    )
    batch.assert_awaited_once_with(["one", "two"])
    (request,) = provider.call_args.args
    assert request.url.path == "/v1/embeddings"
    assert json.loads(request.content) == {
        "model": "text-embedding-3-small",
        "input": ["first second"],
        "dimensions": EMBEDDING_DIMENSIONS,
        "encoding_format": "float",
    }
