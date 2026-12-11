"""Validate saved evaluation runs and publish complete score artifacts."""

from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

from pydantic import BaseModel, ConfigDict, Field

from portfolio_rag.infrastructure.corpus import EvaluationDataset
from portfolio_rag.infrastructure.evaluation.artifacts import CaseRecord, RunManifest


class RunDigests(BaseModel):
    """Identify the exact inputs behind evaluation scores.

    Attributes:
        manifest_sha256:
            SHA-256 of the saved manifest bytes.
        dataset_sha256:
            SHA-256 of the saved dataset bytes.
        cases_sha256:
            SHA-256 of the saved case record bytes.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    manifest_sha256: str = Field(description="SHA-256 of manifest.json.")
    dataset_sha256: str = Field(description="SHA-256 of evaluation.json.")
    cases_sha256: str = Field(description="SHA-256 of cases.jsonl.")


class SavedRun(BaseModel):
    """Validated inputs from a completed benchmark run.

    Attributes:
        manifest:
            Saved run metadata.
        dataset:
            Pinned benchmark questions and expectations.
        records:
            Case captures in dataset order.
        digests:
            SHA-256 of each input file.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    manifest: RunManifest = Field(description="Completed run manifest.")
    dataset: EvaluationDataset = Field(description="Retained benchmark dataset.")
    records: tuple[CaseRecord, ...] = Field(description="Ordered case captures.")
    digests: RunDigests = Field(description="Digests of the three saved inputs.")


def load_saved_run(directory: Path) -> SavedRun:
    """Load and align all three inputs before scoring a completed run.

    Args:
        directory:
            Directory containing the saved benchmark files.

    Returns:
        Validated inputs and their digests.

    Raises:
        OSError:
            An input could not be read.
        ValueError:
            Run data is incomplete, incompatible, or inconsistent.
    """
    manifest_bytes = (directory / "manifest.json").read_bytes()
    manifest = RunManifest.model_validate_json(manifest_bytes)
    if manifest.state != "complete":
        raise ValueError("Only complete runs can be scored")

    dataset_bytes = (directory / "evaluation.json").read_bytes()
    dataset_digest = sha256(dataset_bytes).hexdigest()
    if dataset_digest != manifest.dataset_sha256:
        raise ValueError("Saved dataset digest does not match the manifest")
    dataset = EvaluationDataset.model_validate_json(dataset_bytes)

    case_bytes = (directory / "cases.jsonl").read_bytes()
    records = tuple(
        CaseRecord.model_validate_json(line) for line in case_bytes.splitlines()
    )
    _validate_run(manifest, dataset, records)

    return SavedRun(
        manifest=manifest,
        dataset=dataset,
        records=records,
        digests=RunDigests(
            manifest_sha256=sha256(manifest_bytes).hexdigest(),
            dataset_sha256=dataset_digest,
            cases_sha256=sha256(case_bytes).hexdigest(),
        ),
    )


def write_score_artifact(
    destination: Path, report: BaseModel, *, replace: bool
) -> None:
    """Publish a complete JSON score artifact atomically.

    Args:
        destination:
            Destination file in an existing directory.
        report:
            Score artifact to serialize.
        replace:
            Allow replacing an existing artifact at the destination.

    Raises:
        OSError:
            The artifact could not be written or the destination already exists
            and replacement was disabled.
    """
    write_text_artifact(
        destination, report.model_dump_json(indent=2) + "\n", replace=replace
    )


def write_text_artifact(destination: Path, content: str, *, replace: bool) -> None:
    """Atomically publish a UTF-8 artifact.

    Args:
        destination:
            Output path in an existing directory.
        content:
            Complete artifact text.
        replace:
            Allow replacing an existing artifact at the destination.

    Raises:
        OSError:
            The destination could not be written or already exists without replacement.
    """
    with NamedTemporaryFile(dir=destination.parent, delete=False) as pending:
        temporary = Path(pending.name)
        try:
            pending.write(content.encode("utf-8"))
            pending.close()
            if replace:
                temporary.replace(destination)
            else:
                destination.hardlink_to(temporary)
        finally:
            temporary.unlink(missing_ok=True)


def _validate_run(
    manifest: RunManifest, dataset: EvaluationDataset, records: tuple[CaseRecord, ...]
) -> None:
    """Check input alignment before attributing scores to a completed run.

    Args:
        manifest:
            Saved completed run metadata.
        dataset:
            Retained benchmark expectations.
        records:
            Saved case executions in file order.

    Raises:
        ValueError:
            Case, corpus, index, cutoff, or outcome metadata is inconsistent.
    """
    case_ids = tuple(case.case_id for case in dataset.cases)
    if (
        len(set(case_ids)) != len(case_ids)
        or manifest.case_count != len(case_ids)
        or tuple(record.case_id for record in records) != case_ids
    ):
        raise ValueError("Saved case IDs or order do not match the dataset")
    if (
        dataset.corpus_version != manifest.index.corpus_version
        or manifest.index_id != manifest.index.index_id
    ):
        raise ValueError("Saved corpus or index does not match the manifest")
    if manifest.execution_errors != sum(
        record.execution.error_code is not None for record in records
    ):
        raise ValueError("Saved execution error count does not match the manifest")
    for record in records:
        execution = record.execution
        if (
            execution.top_k != manifest.top_k
            or execution.index not in (None, manifest.index)
            or (execution.result is None) == (execution.error_code is None)
        ):
            raise ValueError(f"{record.case_id}: inconsistent saved execution metadata")
