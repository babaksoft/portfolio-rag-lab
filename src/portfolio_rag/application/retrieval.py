"""Framework-neutral indexing and retrieval contracts."""

from datetime import datetime
from hashlib import sha256
from math import isfinite
from typing import Final, Literal, Protocol, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from portfolio_rag.validation import SHA256_HEX_PATTERN

EMBEDDING_DIMENSIONS: Final = 1536
DEFAULT_TOP_K: Final = 5
MAX_TOP_K = 100

type RetrievalStrategy = Literal["vector", "hybrid"]


class HybridRetrievalConfiguration(BaseModel):
    """Define the effective lexical ranking and fusion settings.

    Attributes:
        lexical_ranker:
            Version of the lexical query and ranking rule.
        lexical_weight:
            Share of the reciprocal rank contribution assigned to lexical search.
        candidate_depth:
            Maximum candidates retrieved from each branch for an answer.
        rank_constant:
            Fixed offset added to each one-based rank before taking its reciprocal.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    lexical_ranker: Literal["postgres-english-ts-rank-v1"] = Field(
        default="postgres-english-ts-rank-v1",
        description="Versioned PostgreSQL lexical query and ranking rule.",
    )
    lexical_weight: float = Field(
        default=0.5, gt=0, lt=1, description="Lexical share of weighted RRF."
    )
    candidate_depth: int = Field(
        default=10,
        ge=DEFAULT_TOP_K,
        le=MAX_TOP_K,
        description="Maximum candidates per branch before fusion.",
    )
    rank_constant: Literal[60] = Field(
        default=60, description="Fixed denominator offset for one-based ranks."
    )


DEFAULT_HYBRID_RETRIEVAL_CONFIGURATION: Final = HybridRetrievalConfiguration()


class RetrievalConfiguration(BaseModel):
    """Define the ranking behavior for the normal answer path.

    Attributes:
        strategy:
            Exact cosine vector search or weighted fusion with lexical search.
        top_k:
            Fixed maximum number of ranked excerpts for an answer.
        hybrid:
            Effective hybrid settings, populated only for the hybrid strategy.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    strategy: RetrievalStrategy = Field(
        default="vector", description="Ranking strategy selected at process startup."
    )
    top_k: Literal[5] = Field(
        default=DEFAULT_TOP_K, description="Maximum number of ranked answer excerpts."
    )
    hybrid: HybridRetrievalConfiguration | None = Field(
        default=None, description="Fusion settings when hybrid retrieval is selected."
    )

    @model_validator(mode="after")
    def validate_hybrid_settings(self) -> Self:
        """Check that the saved ranking settings match the selected strategy.

        Returns:
            The validated configuration.

        Raises:
            ValueError:
                Hybrid settings are missing or provided for vector retrieval.
        """
        if (self.hybrid is not None) != (self.strategy == "hybrid"):
            raise ValueError(
                "Hybrid settings are required only for the hybrid strategy"
            )
        return self


DEFAULT_RETRIEVAL_CONFIGURATION: Final = RetrievalConfiguration()


class RetrievalIndexUnavailableError(ValueError):
    """The requested retrieval build is missing or incompatible."""


class InvalidQueryEmbeddingError(ValueError):
    """The provider returned an unusable query vector."""


class IndexSpecification(BaseModel):
    """Inputs that identify a reproducible index build.

    Attributes:
        corpus_version:
            Hash of the validated manifest and its document digests.
        chunking_revision:
            Version of the chunk boundaries and embedding text construction.
        embedding_model:
            Provider-qualified model ID for both documents and queries.
        embedding_dimensions:
            Number of elements in each stored and query vector.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    corpus_version: str = Field(
        pattern=SHA256_HEX_PATTERN, description="SHA-256 hash of the corpus manifest."
    )
    chunking_revision: str = Field(
        min_length=1, description="Versioned chunking strategy used by this build."
    )
    embedding_model: str = Field(
        min_length=1,
        description="Provider-qualified embedding model used by this build.",
    )
    embedding_dimensions: Literal[1536] = Field(
        default=EMBEDDING_DIMENSIONS, description="Vector length in elements."
    )

    @property
    def index_id(self) -> str:
        """Identify the build by its serialized specification.

        Returns:
            Lowercase SHA-256 digest of the build specification.
        """
        return sha256(self.model_dump_json().encode("utf-8")).hexdigest()


class EvidenceChunk(BaseModel):
    """A contiguous excerpt from a verified corpus artifact.

    Attributes:
        source_id:
            Stable manifest identifier and basename of the Markdown document.
        origin_url:
            Commit-pinned public provenance URL from the corpus manifest.
        start_line:
            One-based first line in the artifact Markdown.
        end_line:
            One-based last line in the artifact Markdown, inclusive.
        text:
            Verbatim excerpt within the line range.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    source_id: str = Field(description="Stable manifest ID of the Markdown document.")
    origin_url: str = Field(description="Commit-pinned HTTPS origin of the source.")
    start_line: int = Field(
        ge=1, description="First artifact Markdown line, one-based."
    )
    end_line: int = Field(ge=1, description="Last artifact Markdown line, inclusive.")
    text: str = Field(min_length=1, description="Verbatim text in the cited range.")


class RankedEvidence(BaseModel):
    """Evidence and the available scores from the configured retrieval strategy.

    Attributes:
        chunk:
            Retrieved excerpt and its source location.
        distance:
            Exact cosine distance, or null for a lexical-only candidate.
        fusion_score:
            Weighted reciprocal rank score for hybrid results, or null for vector.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    chunk: EvidenceChunk = Field(description="Retrieved excerpt and its location.")
    distance: float | None = Field(
        description="Unitless cosine distance, null when absent from the vector list."
    )
    fusion_score: float | None = Field(
        default=None, description="Weighted reciprocal rank score for hybrid retrieval."
    )


class RetrievalResult(BaseModel):
    """Ranked evidence tied to the build used for the query.

    Attributes:
        index:
            Specification whose hash identifies the selected index.
        evidence:
            Retrieved excerpts in rank order.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    index: IndexSpecification = Field(description="Build identity and configuration.")
    evidence: tuple[RankedEvidence, ...] = Field(description="Excerpts in rank order.")


class QueryEmbedding(BaseModel):
    """Provider result for one embedded question.

    Attributes:
        vector:
            Query vector in the document embedding space.
        input_tokens:
            Provider-reported input tokens, when available.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    vector: list[float] = Field(
        description="Query vector in the index embedding space."
    )
    input_tokens: int | None = Field(
        default=None, ge=0, description="Reported input tokens, or null if unavailable."
    )


class Embedder(Protocol):
    """Produce document and query vectors in a single embedding space.

    Attributes:
        model_id:
            Provider-qualified model identifier.
    """

    @property
    def model_id(self) -> str:
        """Identify the model used for both embedding paths.

        Returns:
            Provider-qualified model identifier.
        """
        ...

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed the supplied texts in input order.

        Args:
            texts:
                Prepared document texts.

        Returns:
            One vector per text in input order.
        """
        ...

    async def embed_query(self, query: str) -> QueryEmbedding:
        """Embed a retrieval query.

        Args:
            query:
                Nonblank question to embed.

        Returns:
            Vector in the document embedding space and any reported input usage.
        """
        ...


class RetrievalRepository(Protocol):
    """Store complete indexes and query their evidence."""

    async def find_index(self, index_id: str | None) -> IndexSpecification | None:
        """Resolve a specific index or the active index.

        Args:
            index_id:
                Requested build identifier, or None for the active pointer.

        Returns:
            The matching build specification, if any.
        """
        ...

    async def save(
        self,
        index: IndexSpecification,
        chunks: list[EvidenceChunk],
        vectors: list[list[float]],
    ) -> None:
        """Publish a complete build unless the same build already exists.

        Args:
            index:
                Build configuration and corpus identity.
            chunks:
                Evidence in the same order as the vectors.
            vectors:
                Document embeddings.
        """
        ...

    async def activate(self, index_id: str) -> datetime:
        """Point active retrieval at a complete build.

        Args:
            index_id:
                Identifier of the build to serve.

        Returns:
            Activation time in UTC.

        Raises:
            ValueError:
                The requested build does not exist.
        """
        ...

    async def rank(
        self, index_id: str, vector: list[float], top_k: int
    ) -> tuple[RankedEvidence, ...]:
        """Rank chunks from one complete build by cosine distance.

        Args:
            index_id:
                Identifier of the selected build.
            vector:
                Query vector in that build's embedding space.
            top_k:
                Maximum number of chunks to return.

        Returns:
            The nearest evidence in rank order.
        """
        ...

    async def rank_lexical(
        self, index_id: str, query: str, top_k: int
    ) -> tuple[EvidenceChunk, ...]:
        """Rank matching excerpts from the selected build by lexical relevance.

        Args:
            index_id:
                Identifier of the selected build.
            query:
                The original question text.
            top_k:
                Maximum number of matching chunks to return.

        Returns:
            Matching excerpts in descending lexical rank with stable ties.
        """
        ...


def validate_embedding(vector: list[float]) -> None:
    """Check that a vector can be stored and ranked by cosine distance.

    Args:
        vector:
            Document or query embedding supplied by the provider.

    Raises:
        ValueError:
            The vector is malformed or has no direction.
    """
    if (
        len(vector) != EMBEDDING_DIMENSIONS
        or not all(isfinite(value) for value in vector)
        or not any(vector)
    ):
        raise ValueError("Embedding must be a finite, nonzero 1536-element vector")
