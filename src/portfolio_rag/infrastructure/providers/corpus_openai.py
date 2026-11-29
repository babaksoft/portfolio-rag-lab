"""OpenAI Responses adapter for budgeted offline summary generation."""

from decimal import Decimal
from re import fullmatch
from typing import Final, Literal

from openai import APIError, APIStatusError, OpenAI, omit

from portfolio_rag.application.services import GenerationResponse
from portfolio_rag.infrastructure.db import DbCorpusBudget

MINI_MODEL: Final = "gpt-5.4-mini-2026-03-17"
SOL_MODEL: Final = "gpt-6.2-sol"
CorpusModel = Literal["gpt-5.4-mini-2026-03-17", "gpt-6.2-sol"]
MAX_INPUT_TOKENS = 272_000
MAX_OUTPUT_TOKENS = 8_000

_TOKENS_PER_MILLION = 1_000_000
_RATES_USD_PER_MILLION: dict[CorpusModel, tuple[Decimal, Decimal]] = {
    MINI_MODEL: (Decimal("0.75"), Decimal("4.50")),
    SOL_MODEL: (Decimal("2.00"), Decimal("10.00")),
}
"""Standard short-context prices in USD per million input and output tokens."""
_REASONING: dict[CorpusModel, Literal["low", "medium"]] = {
    MINI_MODEL: "low",
    SOL_MODEL: "medium",
}


def reasoning_effort(model: CorpusModel) -> Literal["low", "medium"]:
    """Return the reasoning setting recorded for this model's runs.

    Args:
        model:
            Supported model identifier selected for the run.

    Returns:
        The configured reasoning effort for that model.
    """
    return _REASONING[model]


def _cost_usd(model: CorpusModel, input_tokens: int, output_tokens: int) -> Decimal:
    """Calculate the USD charge at the model's uncached token rates.

    Args:
        model:
            Model whose uncached prices apply.
        input_tokens:
            Number of input tokens to charge.
        output_tokens:
            Number of output tokens to charge, including reasoning.

    Returns:
        Estimated charge in US dollars.
    """
    input_rate, output_rate = _RATES_USD_PER_MILLION[model]
    return (
        input_tokens * input_rate + output_tokens * output_rate
    ) / _TOKENS_PER_MILLION


def _count_failure(error: APIError) -> str:
    """Report SDK error details using only bounded diagnostic identifiers.

    Args:
        error:
            SDK failure from the input token count request.

    Returns:
        A summary with the error type and any allowed status or identifiers.
    """
    details = [type(error).__name__]
    if isinstance(error, APIStatusError):
        details.append(f"HTTP {error.status_code}")
        for label, value in (("code", error.code), ("request_id", error.request_id)):
            if isinstance(value, str) and fullmatch(r"[A-Za-z0-9_.-]{1,128}", value):
                details.append(f"{label}={value}")

    return f"OpenAI could not count the request input ({', '.join(details)})"


class OpenAICorpusGenerator:
    """Generate one summary without implicit retries or paid tool calls."""

    def __init__(
        self, client: OpenAI, model: CorpusModel, budget: DbCorpusBudget, *, pilot: bool
    ) -> None:
        """Bind the model and ledger and disable hidden adapter retries.

        Args:
            client:
                OpenAI client to configure with implicit retries disabled.
            model:
                Requested model identifier used for inference and cost estimates.
            budget:
                Persistent ledger for inference charges.
            pilot:
                Whether attempts also count against the pilot limit.
        """
        self._client: OpenAI = client.with_options(max_retries=0)
        self._model: CorpusModel = model
        self._budget: DbCorpusBudget = budget
        self._pilot: bool = pilot

    def count_input_tokens(self, instructions: str, source_payload: str) -> int:
        """Get the provider's input count and enforce the local limit.

        Args:
            instructions:
                Summary instructions kept separate from repository content.
            source_payload:
                Serialized selection of approved source text.

        Returns:
            Provider-reported input token count.

        Raises:
            ValueError:
                Counting failed or the input exceeds the local limit.
        """
        try:
            token_count = self._client.responses.input_tokens.count(
                model=self._model,
                instructions=instructions,
                input=source_payload,
                reasoning={"effort": reasoning_effort(self._model)},
                truncation="disabled",
                text={"format": {"type": "json_object"}},
            ).input_tokens
        except APIError as error:
            raise ValueError(_count_failure(error)) from None

        if token_count > MAX_INPUT_TOKENS:
            raise ValueError(
                "input exceeds 272,000 tokens. Narrow the source selection"
            )

        return token_count

    def generate(
        self, instructions: str, source_payload: str, *, input_tokens: int
    ) -> GenerationResponse:
        """Reserve, send, and reconcile one previously counted inference request.

        Args:
            instructions:
                Summary instructions used during counting.
            source_payload:
                Serialized source text used during counting.
            input_tokens:
                Provider count for this exact input.

        Returns:
            The completion with provider-reported identity and token usage.

        Raises:
            ValueError:
                Budget validation or generation failed.
        """
        attempt = self._budget.reserve(
            _cost_usd(self._model, input_tokens, MAX_OUTPUT_TOKENS),
            pilot=self._pilot,
        )
        try:
            response = self._client.responses.create(
                model=self._model,
                instructions=instructions,
                input=source_payload,
                reasoning={"effort": reasoning_effort(self._model)},
                max_output_tokens=MAX_OUTPUT_TOKENS,
                prompt_cache_options={"mode": "explicit"}
                if self._model == SOL_MODEL
                else omit,
                service_tier="default",
                truncation="disabled",
                store=False,
                text={"format": {"type": "json_object"}},
            )
        except APIError:
            raise ValueError(
                "OpenAI corpus generation failed; its reservation was kept"
            ) from None

        usage = response.usage
        if usage is not None:
            self._budget.settle(
                attempt,
                _cost_usd(self._model, usage.input_tokens, usage.output_tokens),
            )
        if response.status != "completed" or not response.output_text.strip():
            raise ValueError("OpenAI did not return a complete summary")
        if response.model != self._model and not (
            self._model == SOL_MODEL and response.model.startswith(f"{SOL_MODEL}-")
        ):
            raise ValueError("OpenAI returned an unexpected model identifier")

        return GenerationResponse(
            text=response.output_text,
            model=response.model,
            input_tokens=usage.input_tokens if usage else None,
            output_tokens=usage.output_tokens if usage else None,
        )
