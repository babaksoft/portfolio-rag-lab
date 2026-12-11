"""Score saved benchmark answers using Ragas Faithfulness."""

import argparse
import asyncio
import os
from pathlib import Path

from pydantic import ValidationError

from portfolio_rag.composition import load_openai_key, score_saved_faithfulness
from portfolio_rag.infrastructure.evaluation import RagasJudgeSettings
from portfolio_rag.infrastructure.providers import open_ragas_judge


async def _score(run: Path, output: Path, model: str) -> int:
    """Score one run using the local OpenAI configuration.

    Args:
        run:
            Saved benchmark directory.
        output:
            New score artifact path.
        model:
            OpenAI judge model ID.

    Returns:
        Count of judge failures saved in the artifact.
    """
    settings = RagasJudgeSettings(model=model)
    api_key = load_openai_key(Path(__file__).resolve().parents[1] / ".env")
    async with open_ragas_judge(settings, api_key) as judge:
        return await score_saved_faithfulness(run, output, settings, judge)


def main() -> None:
    """Run the Faithfulness scoring command.

    Raises:
        SystemExit:
            Help was requested, inputs were invalid, or the judge failed on a case.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True, help="Saved run directory.")
    parser.add_argument(
        "--output", type=Path, required=True, help="New score artifact."
    )
    parser.add_argument("--model", required=True, help="OpenAI judge model ID.")
    arguments = parser.parse_args()
    os.environ["RAGAS_DO_NOT_TRACK"] = "true"
    try:
        errors = asyncio.run(_score(arguments.run, arguments.output, arguments.model))
    except ValidationError:
        parser.exit(1, f"{parser.prog}: saved run or judge configuration is invalid.\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")

    print(f"Saved Faithfulness scores to {arguments.output}.")
    if errors:
        parser.exit(1, f"{parser.prog}: judge failed on {errors} case(s).\n")


if __name__ == "__main__":
    main()
