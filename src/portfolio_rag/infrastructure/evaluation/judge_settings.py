"""Configuration retained with a Faithfulness score artifact."""

from importlib.metadata import version
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RagasJudgeSettings(BaseModel):
    """Judge settings retained with each Faithfulness scoring pass.

    Attributes:
        model:
            Requested OpenAI judge model ID.
        provider:
            Judge API provider.
        ragas_version:
            Installed Ragas version, which defines the metric prompts and defaults.
        max_output_tokens:
            Token cap for each judge completion, including reasoning where applicable.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    model: str = Field(min_length=1, description="Requested OpenAI judge model ID.")
    provider: Literal["openai"] = Field(
        default="openai", description="Judge API provider."
    )
    ragas_version: str = Field(
        default_factory=lambda: version("ragas"),
        description="Installed Ragas version governing prompts and metric defaults.",
    )
    max_output_tokens: int = Field(
        default=4096, gt=0, description="Maximum output tokens per judge completion."
    )
