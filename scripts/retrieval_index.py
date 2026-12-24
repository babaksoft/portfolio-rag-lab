"""Build, query, or activate a local portfolio retrieval index."""

import argparse
import asyncio
import json
from pathlib import Path

from openai import AsyncOpenAI, OpenAIError
from sqlalchemy.exc import SQLAlchemyError

from portfolio_rag import configure_structured_logging
from portfolio_rag.api import ApiSettings
from portfolio_rag.application import DEFAULT_TOP_K, MAX_TOP_K, AnswerError
from portfolio_rag.application.services import (
    ActivateRetrievalIndexService,
    BuildRetrievalIndexService,
    RetrieveEvidenceService,
)
from portfolio_rag.composition import load_openai_key, resolve_database_url
from portfolio_rag.infrastructure.corpus import load_corpus
from portfolio_rag.infrastructure.corpus.indexing import (
    CHUNKING_REVISION,
    prepare_chunks,
)
from portfolio_rag.infrastructure.db import Database, DbRetrievalRepository
from portfolio_rag.infrastructure.providers.embeddings import OpenAIEmbedder

_ROOT = Path(__file__).resolve().parents[1]


def _arg_parser() -> argparse.ArgumentParser:
    """Define the build, query, and activation commands.

    Returns:
        Parser for retrieval index operations.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser(
        "build",
        help="Build or reuse a complete candidate.",
        description="Build a retrieval index for an approved corpus, or reuse the matching complete index.",
    )
    build.add_argument(
        "corpus_dir",
        type=Path,
        metavar="corpus-dir",
        help="Directory containing the approved corpus.",
    )
    query = commands.add_parser(
        "query",
        help="Rank evidence from a candidate or the active index.",
        description="Rank corpus evidence for a question and print the results as JSON.",
    )
    query.add_argument("question", help="Question to rank evidence for.")
    query.add_argument(
        "--index-id",
        metavar="index-id",
        help="Query a specific complete index (default: active index).",
    )
    query.add_argument(
        "--top-k",
        type=_parse_top_k,
        default=DEFAULT_TOP_K,
        metavar=f"1..{MAX_TOP_K}",
        help="Maximum number of evidence results (default: %(default)s).",
    )
    activate = commands.add_parser(
        "activate",
        help="Switch to a verified complete index.",
        description="Make a complete index active for subsequent queries and print its activation timestamp.",
    )
    activate.add_argument(
        "index_id", metavar="index-id", help="ID of the complete index to activate."
    )
    return parser


def _parse_top_k(value: str) -> int:
    """Parse the requested evidence limit.

    Args:
        value:
            Raw value supplied for --top-k.

    Returns:
        Evidence limit within the supported range.

    Raises:
        argparse.ArgumentTypeError:
            The value is not an integer in the supported range.
    """
    message = f"expected an integer from 1 to {MAX_TOP_K}"
    try:
        top_k = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(message) from None
    if not 1 <= top_k <= MAX_TOP_K:
        raise argparse.ArgumentTypeError(message)
    return top_k


async def _run(arguments: argparse.Namespace) -> None:
    """Run the selected command and print one JSON result.

    Args:
        arguments:
            Parsed command and its arguments.

    Raises:
        OSError:
            A local input cannot be accessed.
        ValueError:
            Settings, arguments, or corpus artifacts are invalid.
        OpenAIError:
            An embedding request fails.
        SQLAlchemyError:
            A database operation fails.
    """
    settings = ApiSettings()
    database = Database(
        resolve_database_url(settings),
        connection_timeout_seconds=settings.database_connection_timeout_seconds,
    )
    try:
        repository = DbRetrievalRepository(database.sessions)
        if arguments.command == "activate":
            activated_at = await ActivateRetrievalIndexService(repository).execute(
                arguments.index_id
            )
            print(
                json.dumps(
                    {
                        "index_id": arguments.index_id,
                        "activated_at": activated_at.isoformat(),
                    }
                )
            )
            return

        key = load_openai_key(_ROOT / ".env")
        async with AsyncOpenAI(api_key=key.get_secret_value(), max_retries=0) as client:
            embedder = OpenAIEmbedder(key, query_client=client)
            if arguments.command == "build":
                corpus = load_corpus(arguments.corpus_dir)
                index = await BuildRetrievalIndexService(repository, embedder).execute(
                    corpus.version, CHUNKING_REVISION, prepare_chunks(corpus)
                )
                print(json.dumps({"index_id": index.index_id, **index.model_dump()}))
            else:
                retrieve = RetrieveEvidenceService(
                    repository, embedder, configuration=settings.retrieval_configuration
                )
                result = await retrieve.execute(
                    arguments.question,
                    index_id=arguments.index_id,
                    top_k=arguments.top_k,
                )
                print(
                    json.dumps(
                        {"index_id": result.index.index_id, **result.model_dump()}
                    )
                )
    finally:
        await database.dispose()


def main() -> None:
    """Parse index operations and report failures without connection details.

    Raises:
        SystemExit:
            Help was requested, argument parsing failed, or the operation failed.
    """
    parser = _arg_parser()
    arguments = parser.parse_args()
    configure_structured_logging(service="portfolio-rag-index")

    try:
        asyncio.run(_run(arguments))
    except (AnswerError, OSError, ValueError, OpenAIError, SQLAlchemyError) as exc:
        parser.exit(
            1,
            f"{parser.prog}: error: {arguments.command} failed ({type(exc).__name__}).\n",
        )


if __name__ == "__main__":
    main()
