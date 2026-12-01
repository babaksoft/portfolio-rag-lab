"""Public composition for the offline corpus command."""

from portfolio_rag.composition.offline_corpus.workflow import CorpusGenerationWorkflow
from portfolio_rag.composition.openai_settings import (
    load_openai_key as load_corpus_openai_key,
)

__all__ = ["CorpusGenerationWorkflow", "load_corpus_openai_key"]
