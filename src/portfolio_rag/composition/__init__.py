"""Runtime composition boundary."""

from portfolio_rag.composition.api import create_app
from portfolio_rag.composition.database_url import resolve_database_url
from portfolio_rag.composition.evaluation import (
    EvaluationInputError,
    run_local_evaluation,
)
from portfolio_rag.composition.evaluation_reporting import report_saved_run
from portfolio_rag.composition.evaluation_scoring import (
    EvaluationScores,
    score_saved_run,
)
from portfolio_rag.composition.faithfulness_scoring import (
    FaithfulnessScores,
    score_saved_faithfulness,
)
from portfolio_rag.composition.openai_settings import load_openai_key

__all__ = [
    "EvaluationInputError",
    "EvaluationScores",
    "FaithfulnessScores",
    "create_app",
    "load_openai_key",
    "report_saved_run",
    "resolve_database_url",
    "run_local_evaluation",
    "score_saved_faithfulness",
    "score_saved_run",
]
