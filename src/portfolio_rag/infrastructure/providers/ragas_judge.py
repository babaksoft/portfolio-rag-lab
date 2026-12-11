"""Adapt Ragas Faithfulness to the saved-run judge boundary."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from pydantic import SecretStr

from portfolio_rag.application import FaithfulnessJudge
from portfolio_rag.infrastructure.evaluation import RagasJudgeSettings


@asynccontextmanager
async def open_ragas_judge(
    settings: RagasJudgeSettings, api_key: SecretStr
) -> AsyncGenerator[FaithfulnessJudge]:
    """Open the Ragas judge and close its API client after scoring.

    Args:
        settings:
            Configuration to apply for the scoring pass.
        api_key:
            Masked OpenAI API credential.

    Yields:
        Scorer for questions, answers, and ordered generation excerpts.
    """
    from openai import AsyncOpenAI
    from ragas.metrics.collections import Faithfulness

    from portfolio_rag.infrastructure.providers.ragas_responses import _ResponsesLLM

    async with AsyncOpenAI(api_key=api_key.get_secret_value(), timeout=60.0) as client:
        metric = Faithfulness(llm=_ResponsesLLM(client, settings))

        async def score(question: str, answer: str, contexts: list[str]) -> float:
            """Evaluate one answer using the configured Ragas metric.

            Args:
                question:
                    Original benchmark question.
                answer:
                    Saved answer text.
                contexts:
                    Ordered excerpts sent to generation.

            Returns:
                The Ragas Faithfulness score or NaN if undefined.

            Raises:
                FaithfulnessJudgeError:
                    The judge's API request or structured output failed.
            """
            result = await metric.ascore(
                user_input=question, response=answer, retrieved_contexts=contexts
            )
            return float(result.value)

        yield score
