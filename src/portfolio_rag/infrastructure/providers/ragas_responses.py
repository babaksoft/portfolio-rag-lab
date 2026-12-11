"""Connect Ragas structured prompts to the OpenAI Responses API."""

from openai import APIError, AsyncOpenAI
from pydantic import BaseModel, ValidationError
from ragas.llms import InstructorBaseRagasLLM

from portfolio_rag.application import FaithfulnessJudgeError
from portfolio_rag.infrastructure.evaluation import RagasJudgeSettings


class _ResponsesLLM(InstructorBaseRagasLLM):
    """Generate structured outputs for the asynchronous Ragas judge."""

    _client: AsyncOpenAI
    _settings: RagasJudgeSettings

    def __init__(self, client: AsyncOpenAI, settings: RagasJudgeSettings) -> None:
        """Bind the Responses client and judge settings.

        Args:
            client:
                OpenAI client owned by the judge context manager.
            settings:
                Model ID and output token limit for judge requests.
        """
        self._client = client
        self._settings = settings

    def generate[Output: BaseModel](
        self, prompt: str, response_model: type[Output]
    ) -> Output:
        """Reject synchronous calls to the asynchronous judge.

        Args:
            prompt:
                Rendered Ragas prompt.
            response_model:
                Expected structured output model.

        Raises:
            NotImplementedError:
                This judge requires the asynchronous scoring path.
        """
        raise NotImplementedError("Use asynchronous Ragas scoring with this judge.")

    async def agenerate[Output: BaseModel](
        self, prompt: str, response_model: type[Output]
    ) -> Output:
        """Submit a Ragas prompt with its output schema to OpenAI.

        Args:
            prompt:
                Rendered Ragas prompt.
            response_model:
                Expected structured output model.

        Returns:
            Validated output for the current stage of the metric.

        Raises:
            FaithfulnessJudgeError:
                The request failed, or the response did not contain usable output.
        """
        try:
            response = await self._client.responses.parse(
                model=self._settings.model,
                input=prompt,
                text_format=response_model,
                max_output_tokens=self._settings.max_output_tokens,
                store=False,
            )
        except (APIError, ValidationError):
            raise FaithfulnessJudgeError from None

        parsed = response.output_parsed
        if response.status != "completed" or parsed is None:
            raise FaithfulnessJudgeError
        return parsed
