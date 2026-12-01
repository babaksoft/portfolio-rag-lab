"""Build, query, or activate a local portfolio retrieval index."""

import argparse
import asyncio
import json
from pathlib import Path

from openai import OpenAIError
from sqlalchemy.exc import SQLAlchemyError

from portfolio_rag import configure_structured_logging
from portfolio_rag.api import ApiSettings
from portfolio_rag.application import DEFAULT_TOP_K, MAX_TOP_K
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


async def _run(args: argparse.Namespace) -> None:
    """Run the selected command and print one JSON result.

    Args:
        args:
            Parsed command and its arguments.
    """
    settings = ApiSettings()
    database = Database(
        resolve_database_url(settings),
        connection_timeout_seconds=settings.database_connection_timeout_seconds,
    )
    try:
        repository = DbRetrievalRepository(database.sessions)
        if args.command == "activate":
            activated_at = await ActivateRetrievalIndexService(repository).execute(
                args.index_id
            )
            print(
                json.dumps(
                    {
                        "index_id": args.index_id,
                        "activated_at": activated_at.isoformat(),
                    }
                )
            )
            return

        embedder = OpenAIEmbedder(load_openai_key(_ROOT / ".env"))
        if args.command == "build":
            corpus = load_corpus(args.corpus_directory)
            index = await BuildRetrievalIndexService(repository, embedder).execute(
                corpus.version, CHUNKING_REVISION, prepare_chunks(corpus)
            )
            print(json.dumps({"index_id": index.index_id, **index.model_dump()}))
        else:
            result = await RetrieveEvidenceService(repository, embedder).execute(
                args.question, index_id=args.index_id, top_k=args.top_k
            )
            print(
                json.dumps({"index_id": result.index.index_id, **result.model_dump()})
            )
    finally:
        await database.dispose()


def main() -> None:
    """Parse index operations and report failures without connection details."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="Build or reuse a complete candidate.")
    build.add_argument("corpus_directory", type=Path)
    query = commands.add_parser(
        "query", help="Rank evidence from a candidate or the active index."
    )
    query.add_argument("question")
    query.add_argument("--index-id", help="Query a specific complete candidate.")
    query.add_argument(
        "--top-k", type=int, default=DEFAULT_TOP_K, metavar=f"1..{MAX_TOP_K}"
    )
    activate = commands.add_parser(
        "activate", help="Switch to a verified complete index."
    )
    activate.add_argument("index_id")

    args = parser.parse_args()
    configure_structured_logging(service="portfolio-rag-index")
    try:
        asyncio.run(_run(args))
    except (OSError, ValueError, OpenAIError, SQLAlchemyError) as exc:
        parser.exit(1, f"{args.command} failed ({type(exc).__name__}).\n")


if __name__ == "__main__":
    main()
