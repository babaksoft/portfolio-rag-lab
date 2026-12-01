"""Inspect pinned corpus inputs, generate a candidate, or promote a reviewed version."""

import argparse
import asyncio
import sqlite3
from pathlib import Path
from typing import cast

from openai import OpenAI, OpenAIError
from workflows.errors import WorkflowRuntimeError

from portfolio_rag import configure_structured_logging
from portfolio_rag.application.services import (
    PROMPT_REVISION,
    GenerateCorpusSummaryService,
)
from portfolio_rag.composition.offline_corpus import (
    CorpusGenerationWorkflow,
    load_corpus_openai_key,
)
from portfolio_rag.infrastructure.corpus import load_corpus
from portfolio_rag.infrastructure.corpus.generation import (
    RunSettings,
    SummaryUnit,
    load_summary_units,
    promote_candidate,
    read_snapshot,
)
from portfolio_rag.infrastructure.db import DbCorpusBudget
from portfolio_rag.infrastructure.providers import (
    MAX_OUTPUT_TOKENS,
    MINI_MODEL,
    SOL_MODEL,
    CorpusModel,
    OpenAICorpusGenerator,
    reasoning_effort,
)

_ROOT = Path(__file__).resolve().parents[1]
_WORK = _ROOT / ".corpus-work"


def _arg_parser() -> argparse.ArgumentParser:
    """Define the offline inspection, generation, and promotion commands.

    Returns:
        Parser for inspect, generate, and promote commands.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser(
        "inspect",
        help="Verify the selected Git files locally.",
        description="List the verified files and byte counts from each pinned Git commit.",
    )
    generate = commands.add_parser(
        "generate",
        help="Stage a new candidate using OpenAI.",
        description="Send the selected sources to OpenAI and stage the candidate in .corpus-work/candidates.",
    )
    for command in (inspect, generate):
        command.add_argument(
            "--selection",
            type=Path,
            metavar="selection-file",
            default=_ROOT / "data/portfolio/showcase-sources.json",
            help="JSON file listing the pinned sources (default: %(default)s).",
        )
        command.add_argument(
            "--repositories",
            type=Path,
            metavar="parent-dir",
            default=_ROOT.parent,
            help="Parent directory of the local Git checkouts (default: %(default)s).",
        )
        command.add_argument(
            "--unit", metavar="source-id", help="Select one source ID (default: all)."
        )
    generate.add_argument(
        "--model",
        choices=(MINI_MODEL, SOL_MODEL),
        default=MINI_MODEL,
        help="OpenAI model for generation (default: %(default)s).",
    )
    generate.add_argument(
        "--pilot",
        action="store_true",
        help="Use the USD 2 pilot allowance for one source unit (default: off).",
    )
    generate.add_argument(
        "--confirm-source-review",
        action="store_true",
        required=True,
        help="Confirm that the selected committed files were reviewed for API submission.",
    )
    promote = commands.add_parser(
        "promote",
        help="Publish the exact reviewed corpus version.",
        description="Validate the candidate and evaluation, then publish the approved corpus version locally.",
    )
    promote.add_argument(
        "candidate",
        type=Path,
        metavar="candidate-dir",
        help="Reviewed candidate directory.",
    )
    promote.add_argument(
        "evaluation", type=Path, help="JSON file with the reviewed evaluation cases."
    )
    promote.add_argument(
        "--version",
        metavar="version",
        required=True,
        help="Approved 64-character corpus version.",
    )
    return parser


def _selected_units(selection: Path, source_id: str | None) -> tuple[SummaryUnit, ...]:
    """Resolve an optional unit filter against the configured selection.

    Args:
        selection:
            Path to the JSON source selection.
        source_id:
            Optional identifier of a single unit to keep.

    Returns:
        Matching summary units in selection order.

    Raises:
        ValueError:
            The selection is invalid or no unit matches the requested identifier.
        OSError:
            The selection file cannot be read.
    """
    units = load_summary_units(selection)
    selected = tuple(
        unit for unit in units if source_id is None or unit.source_id == source_id
    )
    if not selected:
        raise ValueError("unknown summary unit")
    return selected


async def _generate(arguments: argparse.Namespace) -> None:
    """Generate and report a candidate using the standard OpenAI endpoint.

    Args:
        arguments:
            Parsed generation options, including selection, model, and pilot flag.

    Raises:
        ValueError:
            The selection, pilot configuration, credentials, or candidate is invalid.
        OSError:
            A local input or candidate artifact cannot be accessed.
        OpenAIError:
            The OpenAI client cannot be initialized.
        WorkflowRuntimeError:
            The generation workflow fails.
    """
    units = _selected_units(arguments.selection, arguments.unit)
    if arguments.pilot and len(units) != 1:
        raise ValueError("a pilot requires one summary unit")

    model = cast(CorpusModel, arguments.model)
    api_key = load_corpus_openai_key(_ROOT / ".env")
    with OpenAI(
        api_key=api_key.get_secret_value(),
        base_url="https://api.openai.com/v1",
        max_retries=0,
        timeout=120.0,
    ) as client:
        workflow = CorpusGenerationWorkflow(
            GenerateCorpusSummaryService(
                OpenAICorpusGenerator(
                    client,
                    model,
                    DbCorpusBudget(_WORK / "budget.sqlite"),
                    pilot=arguments.pilot,
                ),
            ),
            arguments.repositories,
            units,
            _WORK / "candidates",
            RunSettings(
                model=model,
                reasoning=reasoning_effort(model),
                max_output_tokens=MAX_OUTPUT_TOKENS,
                prompt_revision=PROMPT_REVISION,
            ),
        )
        candidate = await workflow.execute()

    print(f"Candidate {load_corpus(candidate / 'corpus').version} at {candidate}")


def _inspect(arguments: argparse.Namespace) -> None:
    """Print the verified file list and local input sizes.

    Args:
        arguments:
            Parsed options identifying the selection, optional unit, and checkouts.

    Raises:
        ValueError:
            The selection or pinned snapshot is invalid.
        OSError:
            The selection file or local checkout cannot be accessed.
    """
    for unit in _selected_units(arguments.selection, arguments.unit):
        print(f"{unit.source_id} {unit.commit}")
        for path, content in read_snapshot(arguments.repositories, unit).items():
            print(f"  {path} ({len(content.encode('utf-8')):,} bytes)")


def _promote(arguments: argparse.Namespace) -> None:
    """Publish the reviewed candidate and report the release path.

    Args:
        arguments:
            Parsed candidate directory, evaluation path, and approved version.

    Raises:
        ValueError:
            The candidate, evaluation, or approved version is invalid.
        OSError:
            A local artifact cannot be read or the release cannot be written.
    """
    release = promote_candidate(
        arguments.candidate,
        arguments.evaluation,
        _ROOT / "data/portfolio/releases",
        arguments.version,
    )
    print(f"Approved release at {release}")


def main() -> None:
    """Dispatch a local corpus operation and report safe diagnostics.

    Raises:
        SystemExit:
            Help was requested, argument parsing failed, or the operation failed.
    """
    parser = _arg_parser()
    arguments = parser.parse_args()
    configure_structured_logging(service="portfolio-rag-corpus-generation")

    try:
        if arguments.command == "inspect":
            _inspect(arguments)
        elif arguments.command == "generate":
            asyncio.run(_generate(arguments))
        else:
            _promote(arguments)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"{parser.prog}: error: Corpus operation failed: {exc}\n")
    except OpenAIError:
        parser.exit(1, f"{parser.prog}: error: Could not initialize OpenAI.\n")
    except WorkflowRuntimeError as exc:
        detail = (
            str(exc.__cause__)
            if isinstance(exc.__cause__, ValueError)
            else "workflow failed"
        )
        parser.exit(1, f"{parser.prog}: error: Corpus generation failed: {detail}\n")


if __name__ == "__main__":
    main()
