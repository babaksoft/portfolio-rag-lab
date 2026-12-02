"""Check the baseline OpenAI adapter without making provider calls."""

from unittest.mock import AsyncMock, Mock

import pytest
from pydantic import SecretStr

from portfolio_rag.application import EMBEDDING_DIMENSIONS
from portfolio_rag.infrastructure.providers.embeddings import OpenAIEmbedder


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_embedder_uses_one_openai_model_for_documents_and_queries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify explicit configuration and delegation for both embedding paths.

    Args:
        monkeypatch:
            Fixture for replacing the LlamaIndex OpenAI integration.
    """
    documents = [[1.0], [2.0]]
    query = [3.0]
    client = Mock(
        aget_text_embedding_batch=AsyncMock(return_value=documents),
        aget_query_embedding=AsyncMock(return_value=query),
    )
    integration = Mock(return_value=client)
    monkeypatch.setattr(
        "portfolio_rag.infrastructure.providers.embeddings.openai.OpenAIEmbedding",
        integration,
    )
    embedder = OpenAIEmbedder(SecretStr("synthetic-key"))

    assert await embedder.embed_documents(["one", "two"]) == documents
    assert await embedder.embed_query("question") == query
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
    client.aget_text_embedding_batch.assert_awaited_once_with(["one", "two"])
    client.aget_query_embedding.assert_awaited_once_with("question")
