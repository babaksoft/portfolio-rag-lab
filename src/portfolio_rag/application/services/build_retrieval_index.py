"""Build a complete index from prepared, verified corpus excerpts."""

from portfolio_rag.application.retrieval import (
    Embedder,
    EvidenceChunk,
    IndexSpecification,
    RetrievalRepository,
    validate_embedding,
)


class BuildRetrievalIndexService:
    """Embed a candidate and persist it without changing active retrieval."""

    def __init__(self, repository: RetrievalRepository, embedder: Embedder) -> None:
        """Bind the index store and document embedder.

        Args:
            repository:
                Store for complete retrieval builds.
            embedder:
                Provider for document vectors.
        """
        self._repository: RetrievalRepository = repository
        self._embedder: Embedder = embedder

    async def execute(
        self,
        corpus_version: str,
        chunking_revision: str,
        prepared_chunks: list[tuple[EvidenceChunk, str]],
    ) -> IndexSpecification:
        """Reuse an existing build or embed and save a new one.

        Args:
            corpus_version:
                Hash of the verified input corpus.
            chunking_revision:
                Version of chunk boundaries and embedding text construction.
            prepared_chunks:
                Verbatim excerpts paired with their prepared embedding texts.

        Returns:
            The configuration and identity of the complete candidate build.

        Raises:
            ValueError:
                The candidate is empty or embedding results are invalid.
        """
        index = IndexSpecification(
            corpus_version=corpus_version,
            chunking_revision=chunking_revision,
            embedding_model=self._embedder.model_id,
        )
        existing = await self._repository.find_index(index.index_id)
        if existing is not None:
            return existing

        if not prepared_chunks:
            raise ValueError("The corpus produced no evidence chunks")
        chunks, texts = zip(*prepared_chunks, strict=True)
        vectors = await self._embedder.embed_documents(list(texts))
        if len(vectors) != len(chunks):
            raise ValueError("Embedding provider returned the wrong number of vectors")
        for vector in vectors:
            validate_embedding(vector)
        await self._repository.save(index, list(chunks), vectors)
        return index
