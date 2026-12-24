"""Combine vector and lexical evidence with weighted reciprocal rank fusion."""

from portfolio_rag.application.retrieval import (
    EvidenceChunk,
    HybridRetrievalConfiguration,
    RankedEvidence,
)

type _ChunkKey = tuple[str, int]


def _chunk_key(chunk: EvidenceChunk) -> _ChunkKey:
    """Identify a chunk within the single build shared by both branches.

    Args:
        chunk:
            Stored excerpt in the selected build.

    Returns:
        The source identifier and first line of the excerpt.
    """
    return chunk.source_id, chunk.start_line


def fuse_ranked_evidence(
    vector: tuple[RankedEvidence, ...],
    lexical: tuple[EvidenceChunk, ...],
    configuration: HybridRetrievalConfiguration,
    top_k: int,
) -> tuple[RankedEvidence, ...]:
    """Fuse the bounded rank lists and keep each excerpt once.

    Args:
        vector:
            Chunks in ascending cosine distance order.
        lexical:
            Chunks in descending lexical relevance order.
        configuration:
            Branch weight and reciprocal rank constant.
        top_k:
            Maximum number of fused results.

    Returns:
        Evidence sorted by descending fusion score, then source and first line.
    """
    chunks = {_chunk_key(chunk): chunk for chunk in lexical}
    distances = {_chunk_key(hit.chunk): hit.distance for hit in vector}
    chunks.update((_chunk_key(hit.chunk), hit.chunk) for hit in vector)
    lexical_weight = configuration.lexical_weight
    rank_constant = configuration.rank_constant
    scores = {
        _chunk_key(hit.chunk): (1 - lexical_weight) / (rank_constant + rank)
        for rank, hit in enumerate(vector, start=1)
    }
    for rank, chunk in enumerate(lexical, start=1):
        key = _chunk_key(chunk)
        scores[key] = scores.get(key, 0.0) + lexical_weight / (rank_constant + rank)

    keys = sorted(scores, key=lambda key: (-scores[key], key))
    return tuple(
        RankedEvidence(
            chunk=chunks[key], distance=distances.get(key), fusion_score=scores[key]
        )
        for key in keys[:top_k]
    )
