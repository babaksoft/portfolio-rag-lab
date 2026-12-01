"""Public boundary for preparing verified Markdown for indexing."""

from portfolio_rag.infrastructure.corpus.indexing.markdown import (
    CHUNKING_REVISION,
    prepare_chunks,
)

__all__ = ["CHUNKING_REVISION", "prepare_chunks"]
