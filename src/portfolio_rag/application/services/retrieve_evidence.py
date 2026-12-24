"""Embed a query and retrieve ranked evidence from one selected build."""

import logging
from collections.abc import Callable
from time import perf_counter

from portfolio_rag import operation_span, record_span_outcome
from portfolio_rag.application.rank_fusion import fuse_ranked_evidence
from portfolio_rag.application.retrieval import (
    DEFAULT_RETRIEVAL_CONFIGURATION,
    MAX_TOP_K,
    Embedder,
    IndexSpecification,
    InvalidQueryEmbeddingError,
    RetrievalConfiguration,
    RetrievalIndexUnavailableError,
    RetrievalRepository,
    RetrievalResult,
    validate_embedding,
)

logger = logging.getLogger(__name__)


class RetrieveEvidenceService:
    """Use the same embedding model to query an active or candidate index.

    Attributes:
        configuration:
            Ranking configuration used for ordinary answer requests.
    """

    def __init__(
        self,
        repository: RetrievalRepository,
        embedder: Embedder,
        *,
        configuration: RetrievalConfiguration = DEFAULT_RETRIEVAL_CONFIGURATION,
    ) -> None:
        """Bind the index store and query embedder.

        Args:
            repository:
                Store for complete retrieval builds.
            embedder:
                Provider for query vectors.
            configuration:
                Ranking configuration for the answer path.
        """
        self._repository: RetrievalRepository = repository
        self._embedder: Embedder = embedder
        self.configuration: RetrievalConfiguration = configuration

    async def execute(
        self,
        query: str,
        *,
        index_id: str | None = None,
        top_k: int | None = None,
        on_index_selected: Callable[[IndexSpecification], None] | None = None,
        on_query_embedded: Callable[[int | None], None] | None = None,
    ) -> RetrievalResult:
        """Rank evidence against a specific candidate or the active index.

        Args:
            query:
                Nonblank text to embed.
            index_id:
                Candidate to verify, or None to capture the active build.
            top_k:
                Optional cutoff override for direct index inspection.
            on_index_selected:
                Optional callback receiving the index before embedding starts.
            on_query_embedded:
                Optional callback receiving reported usage before vector validation.

        Returns:
            Ranked excerpts and the exact index configuration used.

        Raises:
            ValueError:
                The request, selected index, or query embedding is invalid.
        """
        query = query.strip()
        top_k = self.configuration.top_k if top_k is None else top_k
        if not query or not 1 <= top_k <= MAX_TOP_K:
            raise ValueError(f"Use a nonblank query and a top-k from 1 to {MAX_TOP_K}")

        started = perf_counter()
        outcome = "failure"
        with operation_span("retrieve evidence", inference_kind="RETRIEVER") as span:
            try:
                index = await self._repository.find_index(index_id)
                if index is None:
                    raise RetrievalIndexUnavailableError(
                        "Requested retrieval index is unavailable"
                    )
                if on_index_selected is not None:
                    on_index_selected(index)
                if index.embedding_model != self._embedder.model_id:
                    raise RetrievalIndexUnavailableError(
                        "Query embedder differs from the selected index model"
                    )

                embedding = await self._embedder.embed_query(query)
                if on_query_embedded is not None:
                    on_query_embedded(embedding.input_tokens)
                try:
                    validate_embedding(embedding.vector)
                except ValueError:
                    raise InvalidQueryEmbeddingError(
                        "The query vector is invalid"
                    ) from None
                hybrid = self.configuration.hybrid
                depth = top_k if hybrid is None else max(top_k, hybrid.candidate_depth)
                evidence = await self._repository.rank(
                    index.index_id, embedding.vector, depth
                )
                if hybrid is not None:
                    lexical = await self._repository.rank_lexical(
                        index.index_id, query, depth
                    )
                    evidence = fuse_ranked_evidence(evidence, lexical, hybrid, top_k)
                outcome = "success" if evidence else "empty"
                return RetrievalResult(index=index, evidence=evidence)
            finally:
                record_span_outcome(span, outcome)
                if not span.is_recording():
                    logger.info(
                        "Retrieval finished",
                        extra={
                            "event": "retrieval_completed",
                            "duration_ms": round((perf_counter() - started) * 1000, 2),
                            "outcome": outcome,
                        },
                    )
