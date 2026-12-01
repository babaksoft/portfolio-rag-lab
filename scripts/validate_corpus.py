"""Validate a portfolio corpus and its hand-authored evaluation cases."""

import argparse
from pathlib import Path

from portfolio_rag import configure_structured_logging
from portfolio_rag.infrastructure.corpus import load_corpus, load_evaluation_cases


def _arg_parser() -> argparse.ArgumentParser:
    """Define the required corpus and evaluation inputs.

    Returns:
        Parser for the corpus validation command.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "corpus_dir",
        type=Path,
        metavar="corpus-dir",
        help="Directory containing the corpus manifest and documents.",
    )
    parser.add_argument(
        "evaluation_dataset",
        type=Path,
        metavar="evaluation-dataset",
        help="JSON file containing the evaluation cases.",
    )
    return parser


def _validate(corpus_dir: Path, evaluation_dataset: Path) -> None:
    """Validate the artifacts and report their corpus version.

    Args:
        corpus_dir:
            Directory containing the corpus manifest and documents.
        evaluation_dataset:
            JSON file containing evaluation cases for the corpus.

    Raises:
        OSError:
            An artifact cannot be read.
        ValueError:
            A corpus artifact or evaluation case is invalid.
    """
    corpus = load_corpus(corpus_dir)
    dataset = load_evaluation_cases(evaluation_dataset, corpus)

    print(
        f"Validated {len(corpus.documents)} sources and {len(dataset.cases)} cases "
        f"for corpus {corpus.version}."
    )


def main() -> None:
    """Run corpus validation and report input failures.

    Raises:
        SystemExit:
            Help was requested, argument parsing failed, or validation failed.
    """
    parser = _arg_parser()
    arguments = parser.parse_args()
    configure_structured_logging(service="portfolio-rag-corpus-validation")

    try:
        _validate(arguments.corpus_dir, arguments.evaluation_dataset)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: error: Validation failed: {exc}\n")


if __name__ == "__main__":
    main()
