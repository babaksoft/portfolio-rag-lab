"""LlamaIndex-backed OpenAI embeddings for documents and queries."""

from typing import cast

from llama_index.embeddings.openai import OpenAIEmbedding  # type: ignore[import-untyped]
from pydantic import SecretStr

from portfolio_rag.application import EMBEDDING_DIMENSIONS

_MODEL = "text-embedding-3-small"


class OpenAIEmbedder:
    """Embed texts in the development baseline's OpenAI vector space."""

    def __init__(self, api_key: SecretStr) -> None:
        """Configure a bounded OpenAI client.

        Args:
            api_key:
                Credential for the OpenAI embeddings API.
        """
        self._client: OpenAIEmbedding = OpenAIEmbedding(
            api_key=api_key.get_secret_value(),
            model=_MODEL,
            dimensions=EMBEDDING_DIMENSIONS,
            embed_batch_size=32,
            timeout=15.0,
            max_retries=0,
        )

    @property
    def model_id(self) -> str:
        """Identify the configured embedding model.

        Returns:
            Provider-qualified identifier shared by documents and queries.
        """
        return f"openai/{_MODEL}"

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed prepared document texts in input order.

        Args:
            texts:
                Document excerpts with their heading context.

        Returns:
            One embedding per input in order.
        """
        return cast(
            list[list[float]], await self._client.aget_text_embedding_batch(texts)
        )

    async def embed_query(self, query: str) -> list[float]:
        """Embed a retrieval question.

        Args:
            query:
                Nonblank query text.

        Returns:
            Query embedding in the same vector space as the documents.
        """
        return cast(list[float], await self._client.aget_query_embedding(query))
