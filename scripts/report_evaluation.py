"""Report a completed portfolio benchmark run offline."""

import argparse
from pathlib import Path

from pydantic import ValidationError

from portfolio_rag.composition import report_saved_run


def main() -> None:
    """Combine saved run artifacts and print the generated report path.

    Raises:
        SystemExit:
            Help was requested or the report could not be generated.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run", type=Path, required=True, help="Saved run with scores.json."
    )
    parser.add_argument("--faithfulness", type=Path, help="Saved Faithfulness scores.")
    parser.add_argument(
        "--review", type=Path, help="Human required-fact judgments in JSON."
    )
    arguments = parser.parse_args()
    try:
        destination = report_saved_run(
            arguments.run, faithfulness=arguments.faithfulness, review=arguments.review
        )
    except ValidationError:
        parser.exit(1, f"{parser.prog}: a saved artifact does not match its schema.\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")

    print(f"Saved evaluation report to {destination}.")


if __name__ == "__main__":
    main()
