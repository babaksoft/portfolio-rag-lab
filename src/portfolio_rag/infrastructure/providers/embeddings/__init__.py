"""Public boundary for embedding provider integrations."""

from portfolio_rag.infrastructure.providers.embeddings.openai import OpenAIEmbedder

__all__ = ["OpenAIEmbedder"]
