"""Versioned local benchmark artifacts and rate-based cost estimates."""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from portfolio_rag.application import (
    AnswerExecution,
    IndexSpecification,
    RetrievalConfiguration,
)

_TOKENS_PER_MILLION = Decimal(1_000_000)


class Pricing(BaseModel):
    """Rates supplied by the operator for the configured benchmark models.

    Attributes:
        as_of:
            Date the quoted rates apply to.
        source:
            Reference for the rates and any assumptions.
        embedding_model:
            Provider-qualified query embedding model.
        generation_model:
            Configured generation model ID.
        embedding_input:
            USD per million query embedding input tokens.
        generation_input:
            USD per million generation input tokens at the assumed uncached rate.
        generation_output:
            USD per million generation output tokens.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    as_of: date = Field(description="Effective date of the rate assumptions.")
    source: str = Field(min_length=1, description="Rate source and assumptions.")
    embedding_model: str = Field(description="Provider-qualified embedding model.")
    generation_model: str = Field(description="Generation model ID.")
    embedding_input: Decimal = Field(
        ge=0, description="USD per million embedding tokens."
    )
    generation_input: Decimal = Field(ge=0, description="USD per million input tokens.")
    generation_output: Decimal = Field(
        ge=0, description="USD per million output tokens."
    )


class RunManifest(BaseModel):
    """Inputs and completion state for one benchmark run directory.

    Attributes:
        schema_version:
            Version of the manifest and accompanying case records.
        state:
            Running until every case is written, then complete.
        started_at:
            UTC run start.
        finished_at:
            UTC completion time, or null until all cases are written.
        revision:
            Git commit of the checkout running the benchmark, if known.
        dirty:
            Whether the checkout had changes at run start, or null if unknown.
        dataset_sha256:
            SHA-256 digest of the bytes saved as evaluation.json.
        index_id:
            Explicit build ID queried by every case.
        index:
            Build specification, including pinned corpus and embedding settings.
        top_k:
            Retrieval cutoff used by the case records and recall scorer.
        retrieval:
            Effective answer ranking configuration. Required in version 2;
            version 1 used vector search with the recorded top_k.
        pricing:
            Prices and model identities used for the case estimates.
        case_count:
            Number of cases in the pinned dataset.
        execution_errors:
            Number of cases with a classified error, or null until complete.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal[1, 2] = Field(
        default=1, description="Artifact schema version."
    )
    state: Literal["running", "complete"] = Field(description="Run completion state.")
    started_at: datetime = Field(description="UTC start timestamp.")
    finished_at: datetime | None = Field(
        default=None, description="UTC completion time."
    )
    revision: str | None = Field(description="Git commit, or null when unavailable.")
    dirty: bool | None = Field(description="Git working-tree state, if known.")
    dataset_sha256: str = Field(description="SHA-256 of the retained dataset bytes.")
    index_id: str = Field(description="Selected complete index ID.")
    index: IndexSpecification = Field(description="Pinned build specification.")
    top_k: int = Field(description="Maximum number of retrieval candidates.")
    retrieval: RetrievalConfiguration | None = Field(
        default=None,
        description="Effective ranking settings for version 2; absent in version 1.",
    )
    pricing: Pricing = Field(description="Dated model rates in USD per million tokens.")
    case_count: int = Field(description="Number of cases expected in cases.jsonl.")
    execution_errors: int | None = Field(default=None, description="Final error count.")

    @model_validator(mode="after")
    def validate_retrieval_configuration(self) -> Self:
        """Check retrieval metadata against the manifest version and cutoff.

        Returns:
            The validated manifest.

        Raises:
            ValueError:
                The ranking configuration is missing, unexpected, or inconsistent.
        """
        if self.schema_version == 2 and self.retrieval is None:
            raise ValueError("Version 2 run manifests require retrieval settings")
        if self.retrieval is not None and (
            self.schema_version != 2 or self.retrieval.top_k != self.top_k
        ):
            raise ValueError("Retrieval settings do not match the manifest")
        return self


class CaseRecord(BaseModel):
    """One saved case execution and its estimated USD costs.

    Attributes:
        case_id:
            Case ID in the retained dataset.
        execution:
            Answer-path capture, including evidence, result or error, timing, and usage.
        query_embedding_usd:
            Estimated query cost. Null means attempted with unknown usage.
        generation_usd:
            Estimated generation cost. Null means usage or applicable rate is unknown.
        total_usd:
            Sum of both components when known, or null for a partial estimate.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    case_id: str = Field(description="Stable case ID in evaluation.json.")
    execution: AnswerExecution = Field(description="Captured normal answer execution.")
    query_embedding_usd: Decimal | None = Field(
        description="Estimated query cost in USD."
    )
    generation_usd: Decimal | None = Field(
        description="Estimated generation cost in USD."
    )
    total_usd: Decimal | None = Field(
        description="Complete estimated case cost in USD."
    )


def build_case_record(
    case_id: str, execution: AnswerExecution, pricing: Pricing
) -> CaseRecord:
    """Apply the saved rates to reported usage for one case.

    Args:
        case_id:
            Dataset identifier for the case.
        execution:
            Captured answer-path evidence, outcome, and usage.
        pricing:
            Rates for the configured models.

    Returns:
        Case record with zero for skipped calls and null for unknown cost.
    """
    embedding_cost: Decimal | None = Decimal(0)
    if execution.query_embedding_attempted:
        tokens = execution.query_embedding_input_tokens
        embedding_cost = (
            pricing.embedding_input * tokens / _TOKENS_PER_MILLION
            if tokens is not None
            else None
        )

    generation = execution.generation
    generation_cost: Decimal | None = Decimal(0)
    if generation is None and execution.generation_ms is not None:
        generation_cost = None
    elif generation is not None and generation.excerpt_count:
        generation_cost = None
        if (
            generation.input_tokens is not None
            and generation.output_tokens is not None
            and generation.requested_model == pricing.generation_model
            and generation.returned_model in (None, pricing.generation_model)
        ):
            generation_cost = (
                pricing.generation_input * generation.input_tokens
                + pricing.generation_output * generation.output_tokens
            ) / _TOKENS_PER_MILLION

    return CaseRecord(
        case_id=case_id,
        execution=execution,
        query_embedding_usd=embedding_cost,
        generation_usd=generation_cost,
        total_usd=(
            embedding_cost + generation_cost
            if embedding_cost is not None and generation_cost is not None
            else None
        ),
    )


def write_manifest(directory: Path, manifest: RunManifest) -> None:
    """Publish a complete manifest file even if an update is interrupted.

    Args:
        directory:
            Output directory owned by this invocation.
        manifest:
            Run state and its inputs.
    """
    pending = directory / "manifest.json.tmp"
    exclude = {"retrieval"} if manifest.schema_version == 1 else None
    pending.write_text(
        manifest.model_dump_json(indent=2, exclude=exclude) + "\n", encoding="utf-8"
    )
    pending.replace(directory / "manifest.json")
