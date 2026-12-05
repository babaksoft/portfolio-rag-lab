"""Typed configuration for the Streamlit process."""

from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class UiSettings(BaseSettings):
    """Environment-backed UI process settings.

    Attributes:
        api_base_url:
            Base HTTP URL of the FastAPI backend used by the UI process.
        browser_messages:
            Send message requests from the browser through the authenticated edge.
        api_timeout_seconds:
            Maximum time in seconds allowed for one backend API request.
    """

    model_config = SettingsConfigDict(
        env_prefix="PORTFOLIO_RAG_UI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    api_base_url: AnyHttpUrl = Field(
        default=AnyHttpUrl("http://127.0.0.1:8000"),
        description="Base HTTP URL of the FastAPI backend used by the UI process.",
    )
    browser_messages: bool = Field(
        default=False,
        description="Use the same-origin browser API instead of the local HTTP client.",
    )
    api_timeout_seconds: float = Field(
        default=25.0,
        gt=0,
        le=30,
        description="Maximum time in seconds allowed for one backend API request.",
    )
