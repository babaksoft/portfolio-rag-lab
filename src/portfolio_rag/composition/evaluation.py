"""Validate local benchmark inputs and persist an ordered run."""

import subprocess
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from portfolio_rag.application import (
    DEFAULT_TOP_K,
    AnswerGenerator,
    Embedder,
    RetrievalRepository,
)
from portfolio_rag.application.services import (
    AnswerMessageService,
    RetrieveEvidenceService,
    RunEvaluationService,
)
from portfolio_rag.infrastructure.corpus import load_corpus, validate_evaluation_cases
from portfolio_rag.infrastructure.evaluation import (
    Pricing,
    RunManifest,
    build_case_record,
    write_manifest,
)


class EvaluationInputError(ValueError):
    """Report a safe benchmark configuration mismatch."""


async def run_local_evaluation(
    *,
    corpus_dir: Path,
    dataset_path: Path,
    index_id: str,
    output_dir: Path,
    pricing: Pricing,
    repository: RetrievalRepository,
    embedder: Embedder,
    generator: AnswerGenerator,
    generation_model: str,
    checkout: Path,
) -> int:
    """Validate benchmark inputs, execute all cases, and save the run.

    Args:
        corpus_dir:
            Directory containing the verified corpus.
        dataset_path:
            Dataset to validate against the corpus and retain byte-for-byte.
        index_id:
            ID of the complete index to use throughout the run.
        output_dir:
            New directory for this invocation's artifacts.
        pricing:
            Dated cost assumptions for the configured models.
        repository:
            Store providing complete retrieval indexes.
        embedder:
            Query embedding provider.
        generator:
            Answer generation provider.
        generation_model:
            Configured generation model ID.
        checkout:
            Source tree used to capture the running revision.

    Returns:
        Number of cases ending in a classified execution error.

    Raises:
        EvaluationInputError:
            The corpus, index, embedder, or pricing inputs are incompatible.
        ValueError:
            The corpus or dataset is invalid.
        OSError:
            An input cannot be read or an artifact cannot be written.
    """
    corpus = load_corpus(corpus_dir)
    dataset_bytes = dataset_path.read_bytes()
    dataset = validate_evaluation_cases(dataset_bytes, corpus)
    index = await repository.find_index(index_id)
    if index is None or index.index_id != index_id:
        raise EvaluationInputError("Requested complete index is unavailable")
    if index.corpus_version != corpus.version:
        raise EvaluationInputError(
            "Requested index does not match the benchmark corpus"
        )
    if index.embedding_model != embedder.model_id:
        raise EvaluationInputError("Requested index does not match the query embedder")
    if (
        pricing.embedding_model != index.embedding_model
        or pricing.generation_model != generation_model
    ):
        raise EvaluationInputError("Pricing model IDs must match the benchmark models")

    revision, dirty = _checkout_state(checkout)
    manifest = RunManifest(
        state="running",
        started_at=datetime.now(UTC),
        revision=revision,
        dirty=dirty,
        dataset_sha256=sha256(dataset_bytes).hexdigest(),
        index_id=index_id,
        index=index,
        top_k=DEFAULT_TOP_K,
        pricing=pricing,
        case_count=len(dataset.cases),
    )
    output_dir.mkdir(parents=True)
    (output_dir / "evaluation.json").write_bytes(dataset_bytes)
    write_manifest(output_dir, manifest)

    service = RunEvaluationService(
        AnswerMessageService(RetrieveEvidenceService(repository, embedder), generator)
    )
    questions = {case.case_id: case.question for case in dataset.cases}
    errors = 0
    with (output_dir / "cases.jsonl").open("x", encoding="utf-8") as cases:
        async for case_id, execution in service.execute(questions, index_id=index_id):
            cases.write(
                build_case_record(case_id, execution, pricing).model_dump_json() + "\n"
            )
            cases.flush()
            errors += int(execution.error_code is not None)

    write_manifest(
        output_dir,
        manifest.model_copy(
            update={
                "state": "complete",
                "finished_at": datetime.now(UTC),
                "execution_errors": errors,
            }
        ),
    )
    return errors


def _checkout_state(checkout: Path) -> tuple[str | None, bool | None]:
    """Read the commit and working-tree state without changing the checkout.

    Args:
        checkout:
            Source directory from which the runner was loaded.

    Returns:
        Revision and dirty flag, or nulls when Git metadata is unavailable.
    """
    try:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=checkout,
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        status = subprocess.check_output(
            ["git", "status", "--porcelain"],
            cwd=checkout,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError):
        return None, None
    return revision, bool(status)
