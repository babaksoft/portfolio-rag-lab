"""Public application boundary."""

from portfolio_rag.application.identity import (
    AuthenticationError,
    AuthorizationError,
    IdentityResolver,
    IdentityVerifier,
    SigningKeyError,
)
from portfolio_rag.application.retrieval import (
    DEFAULT_TOP_K,
    EMBEDDING_DIMENSIONS,
    MAX_TOP_K,
    Embedder,
    EvidenceChunk,
    IndexSpecification,
    RankedEvidence,
    RetrievalRepository,
    RetrievalResult,
)

__all__ = [
    "DEFAULT_TOP_K",
    "EMBEDDING_DIMENSIONS",
    "MAX_TOP_K",
    "AuthenticationError",
    "AuthorizationError",
    "Embedder",
    "EvidenceChunk",
    "IdentityResolver",
    "IdentityVerifier",
    "IndexSpecification",
    "RankedEvidence",
    "RetrievalRepository",
    "RetrievalResult",
    "SigningKeyError",
]
