"""OpenAI query embeddings with usage and LlamaIndex document embeddings."""

import asyncio
from typing import cast

import httpx
from llama_index.embeddings.openai import OpenAIEmbedding  # type: ignore[import-untyped]
from openai import APIError, APITimeoutError, AsyncOpenAI
from pydantic import SecretStr

from portfolio_rag import operation_span, record_span_outcome
from portfolio_rag.application import (
    EMBEDDING_DIMENSIONS,
    AnswerError,
    AnswerErrorCode,
    QueryEmbedding,
)

_MODEL = "text-embedding-3-small"


class OpenAIEmbedder:
    """Embed texts in the development baseline's OpenAI vector space."""

    def __init__(
        self,
        api_key: SecretStr,
        *,
        query_client: AsyncOpenAI,
        timeout_seconds: float = 15.0,
        async_http_client: httpx.AsyncClient | None = None,
    ) -> None:
        """Configure a bounded OpenAI client.

        Args:
            api_key:
                Credential for the OpenAI embeddings API.
            query_client:
                Process-owned client for query requests and usage.
            timeout_seconds:
                Provider timeout and total query embedding deadline in seconds.
            async_http_client:
                Optional HTTP client owned by the process.
        """
        self._timeout_seconds: float = timeout_seconds
        self._query_client: AsyncOpenAI = query_client.with_options(max_retries=0)
        self._client: OpenAIEmbedding = OpenAIEmbedding(
            api_key=api_key.get_secret_value(),
            model=_MODEL,
            dimensions=EMBEDDING_DIMENSIONS,
            embed_batch_size=32,
            timeout=timeout_seconds,
            async_http_client=async_http_client,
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

    async def embed_query(self, query: str) -> QueryEmbedding:
        """Embed a retrieval question.

        Args:
            query:
                Nonblank query text.

        Returns:
            Query vector in the document embedding space and any reported input usage.

        Raises:
            AnswerError:
                OpenAI failed to produce the embedding within the query deadline.
        """
        with operation_span("embed query", inference_kind="EMBEDDING") as span:
            span.set_attribute("embedding.model_name", _MODEL)
            outcome = "failure"
            error_code: AnswerErrorCode | None = None
            try:
                async with asyncio.timeout(self._timeout_seconds):
                    response = await self._query_client.embeddings.create(
                        input=[query.replace("\n", " ")],
                        model=_MODEL,
                        dimensions=EMBEDDING_DIMENSIONS,
                        encoding_format="float",
                        timeout=self._timeout_seconds,
                    )
                usage = getattr(response, "usage", None)
                embedding = QueryEmbedding(
                    vector=response.data[0].embedding if response.data else [],
                    input_tokens=getattr(usage, "prompt_tokens", None),
                )
                if embedding.input_tokens is not None:
                    span.set_attribute("embedding.token_count", embedding.input_tokens)
                outcome = "success"
                return embedding
            except (TimeoutError, APITimeoutError):
                outcome = "timeout"
                error_code = "provider_timeout"
                raise AnswerError(error_code) from None
            except APIError:
                error_code = "provider_unavailable"
                raise AnswerError(error_code) from None
            finally:
                record_span_outcome(span, outcome, error_code=error_code)
