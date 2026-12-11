"""Score a saved answer for support from its submitted evidence."""

from math import isfinite
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from portfolio_rag.application.answers import AnswerExecution
from portfolio_rag.application.faithfulness import (
    FaithfulnessJudge,
    FaithfulnessJudgeError,
)


class FaithfulnessCaseScore(BaseModel):
    """Faithfulness result for one saved case.

    Attributes:
        case_id:
            Stable dataset case identifier.
        status:
            Whether the case was scored or why its score is unavailable.
        score:
            Score in [0, 1], or null when unavailable.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    case_id: str = Field(description="Stable case ID in evaluation.json.")
    status: Literal[
        "scored",
        "abstained",
        "execution_error",
        "missing_context",
        "judge_error",
        "undefined",
    ] = Field(description="Score status or reason the case has a null score.")
    score: float | None = Field(
        default=None, ge=0, le=1, description="Faithfulness score or null."
    )


class ScoreFaithfulnessService:
    """Map one captured answer execution to the configured judge."""

    _judge: FaithfulnessJudge

    def __init__(self, judge: FaithfulnessJudge) -> None:
        """Store the judge for eligible cases.

        Args:
            judge:
                Async scorer accepting a question, answer, and ordered excerpt texts.
        """
        self._judge = judge

    async def execute(
        self, case_id: str, question: str, execution: AnswerExecution
    ) -> FaithfulnessCaseScore:
        """Evaluate the answer text using the same evidence sent to generation.

        Args:
            case_id:
                Case identifier in the pinned dataset.
            question:
                Original question in the pinned dataset.
            execution:
                Saved normal answer-path capture.

        Returns:
            The score or the reason it is unavailable.
        """
        if execution.result is None:
            return FaithfulnessCaseScore(case_id=case_id, status="execution_error")
        if execution.result.status == "abstained":
            return FaithfulnessCaseScore(case_id=case_id, status="abstained")
        if not execution.sent_evidence:
            return FaithfulnessCaseScore(case_id=case_id, status="missing_context")

        if not execution.result.answer.strip():
            return FaithfulnessCaseScore(case_id=case_id, status="undefined")

        contexts = [evidence.chunk.text for evidence in execution.sent_evidence]
        try:
            score = await self._judge(question, execution.result.answer, contexts)
        except FaithfulnessJudgeError:
            return FaithfulnessCaseScore(case_id=case_id, status="judge_error")

        if not isfinite(score) or not 0 <= score <= 1:
            return FaithfulnessCaseScore(case_id=case_id, status="undefined")
        return FaithfulnessCaseScore(case_id=case_id, status="scored", score=score)
