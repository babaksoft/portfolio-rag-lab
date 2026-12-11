"""Score a saved benchmark and publish one Faithfulness artifact."""

from math import fsum
from pathlib import Path
from typing import Literal

from pydantic import Field

from portfolio_rag.application import FaithfulnessJudge
from portfolio_rag.application.services import (
    FaithfulnessCaseScore,
    ScoreFaithfulnessService,
)
from portfolio_rag.infrastructure.evaluation import (
    RagasJudgeSettings,
    RunDigests,
    load_saved_run,
    write_score_artifact,
)


class _FaithfulnessScores(RunDigests):
    """Versioned Faithfulness results tied to an exact set of saved inputs.

    Attributes:
        schema_version:
            Version of the score format and case eligibility rules.
        judge:
            Settings for the judge used in this pass.
        cases:
            Case results in dataset order.
        scored_count:
            Number of finite scores included in the mean.
        mean:
            Mean Faithfulness, or null when no cases received a score.
    """

    schema_version: Literal[1] = Field(
        default=1, description="Faithfulness format version."
    )
    judge: RagasJudgeSettings = Field(
        description="Judge settings applied in this pass."
    )
    cases: tuple[FaithfulnessCaseScore, ...] = Field(
        description="Ordered case results."
    )
    scored_count: int = Field(description="Number of cases contributing to the mean.")
    mean: float | None = Field(description="Mean of available scores, or null if none.")


async def score_saved_faithfulness(
    directory: Path,
    destination: Path,
    settings: RagasJudgeSettings,
    judge: FaithfulnessJudge,
) -> int:
    """Validate a saved run and write its Faithfulness results to a new file.

    Args:
        directory:
            Directory containing the saved benchmark files.
        destination:
            Path for this scoring pass, in an existing directory.
        settings:
            Judge configuration to record alongside the scores.
        judge:
            Scorer configured with those settings.

    Returns:
        The number of cases that failed at the judge.

    Raises:
        OSError:
            An input could not be read, the destination already exists,
            or the artifact could not be written.
        ValueError:
            Run data is incomplete, incompatible, or inconsistent.
    """
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Score output already exists: {destination}")
    if not destination.parent.is_dir():
        raise FileNotFoundError(
            f"Score output directory does not exist: {destination.parent}"
        )

    run = load_saved_run(directory)
    scorer = ScoreFaithfulnessService(judge)
    cases = [
        await scorer.execute(case.case_id, case.question, record.execution)
        for case, record in zip(run.dataset.cases, run.records, strict=True)
    ]
    scores = [case.score for case in cases if case.score is not None]
    report = _FaithfulnessScores(
        manifest_sha256=run.digests.manifest_sha256,
        dataset_sha256=run.digests.dataset_sha256,
        cases_sha256=run.digests.cases_sha256,
        judge=settings,
        cases=tuple(cases),
        scored_count=len(scores),
        mean=fsum(scores) / len(scores) if scores else None,
    )
    write_score_artifact(destination, report, replace=False)
    return sum(case.status == "judge_error" for case in cases)
