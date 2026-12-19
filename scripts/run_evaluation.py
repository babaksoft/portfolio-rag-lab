"""Run a pinned portfolio benchmark and save its case-level artifacts."""

import argparse
import asyncio
from pathlib import Path

import httpx
from openai import AsyncOpenAI, OpenAIError
from sqlalchemy.exc import SQLAlchemyError

from portfolio_rag import configure_structured_logging
from portfolio_rag.api import ApiSettings
from portfolio_rag.composition import (
    EvaluationInputError,
    load_openai_key,
    resolve_database_url,
    run_local_evaluation,
)
from portfolio_rag.infrastructure.db import Database, DbRetrievalRepository
from portfolio_rag.infrastructure.evaluation import Pricing
from portfolio_rag.infrastructure.providers.answers import OpenAIAnswerGenerator
from portfolio_rag.infrastructure.providers.embeddings import OpenAIEmbedder

_ROOT = Path(__file__).resolve().parents[1]


async def _run(arguments: argparse.Namespace) -> int:
    """Wire the local database and the normal answer providers.

    Args:
        arguments:
            Parsed corpus, dataset, index, pricing, and output arguments.

    Returns:
        Number of execution errors in the completed run.
    """
    pricing = Pricing.model_validate_json(arguments.pricing.read_bytes())
    settings = ApiSettings()
    key = load_openai_key(_ROOT / ".env")
    database = Database(
        resolve_database_url(settings),
        connection_timeout_seconds=settings.database_connection_timeout_seconds,
    )
    transport = httpx.AsyncClient(follow_redirects=False)
    try:
        async with AsyncOpenAI(
            api_key=key.get_secret_value(), http_client=transport, max_retries=0
        ) as client:
            return await run_local_evaluation(
                corpus_dir=arguments.corpus,
                dataset_path=arguments.dataset,
                index_id=arguments.index_id,
                output_dir=arguments.output,
                pricing=pricing,
                repository=DbRetrievalRepository(database.sessions),
                embedder=OpenAIEmbedder(
                    key,
                    query_client=client,
                    timeout_seconds=5.0,
                    async_http_client=transport,
                ),
                generator=OpenAIAnswerGenerator(client),
                generation_model=OpenAIAnswerGenerator.model_id,
                checkout=_ROOT,
                retrieval_configuration=settings.retrieval_configuration,
            )
    finally:
        await database.dispose()


def main() -> None:
    """Parse benchmark inputs and return a nonzero exit status for errors.

    Raises:
        SystemExit:
            Help was requested, inputs were invalid, or the run had errors.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--corpus", type=Path, required=True, help="Verified corpus directory."
    )
    parser.add_argument(
        "--dataset", type=Path, required=True, help="Pinned evaluation JSON."
    )
    parser.add_argument(
        "--index-id", required=True, help="ID of the complete index to query."
    )
    parser.add_argument(
        "--pricing", type=Path, required=True, help="JSON file of dated rates."
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="New run output directory."
    )
    arguments = parser.parse_args()
    configure_structured_logging(service="portfolio-rag-evaluation")

    try:
        errors = asyncio.run(_run(arguments))
    except EvaluationInputError as exc:
        parser.exit(1, f"{parser.prog}: {exc}.\n")
    except FileExistsError:
        parser.exit(1, f"{parser.prog}: output directory already exists.\n")
    except (OSError, ValueError, OpenAIError, SQLAlchemyError) as exc:
        parser.exit(1, f"{parser.prog}: evaluation failed ({type(exc).__name__}).\n")

    print(f"Saved evaluation to {arguments.output} ({errors} execution errors).")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
