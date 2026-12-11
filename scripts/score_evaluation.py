"""Score a completed portfolio benchmark run offline."""

import argparse
from pathlib import Path

from pydantic import ValidationError

from portfolio_rag.composition import score_saved_run


def main() -> None:
    """Score the requested run and print the resulting artifact path.

    Raises:
        SystemExit:
            Help was requested or the scores could not be saved.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True, help="Saved run directory.")
    arguments = parser.parse_args()
    try:
        destination = score_saved_run(arguments.run)
    except ValidationError:
        parser.exit(1, f"{parser.prog}: saved run data does not match its schema.\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")

    print(f"Saved deterministic scores to {destination}.")


if __name__ == "__main__":
    main()
