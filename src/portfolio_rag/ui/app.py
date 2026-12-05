"""Streamlit entry point for the portfolio assistant."""

import logging

import streamlit as st
from opentelemetry.trace import Tracer
from pydantic import ValidationError
from pydantic_settings import SettingsError

from portfolio_rag import configure_structured_logging
from portfolio_rag.infrastructure.telemetry import TraceSettings, create_trace_provider
from portfolio_rag.ui import (
    ApiClientError,
    MessageResult,
    PortfolioApiClient,
    UiSettings,
)
from portfolio_rag.ui.browser_messages import browser_message

logger = logging.getLogger(__name__)


@st.cache_resource
def _get_tracer(endpoint: str) -> Tracer:
    """Share one trace exporter across Streamlit sessions and reruns.

    Args:
        endpoint:
            Full OTLP/HTTP trace ingestion URL.

    Returns:
        Tracer for the Streamlit process.
    """
    return create_trace_provider(endpoint, "portfolio-rag-ui").get_tracer(__name__)


def run() -> None:
    """Render the message form and display answers and their evidence."""
    configure_structured_logging(service="portfolio-rag-ui")
    st.set_page_config(page_title="Portfolio Retrieval Lab", page_icon="🔎")
    st.title("Portfolio Retrieval Lab")

    if st.context.headers.get("X-Amzn-Oidc-Data") is not None:
        st.html('<a href="/auth/logout" target="_self">Sign out</a>')

    try:
        settings = UiSettings()
        endpoint = TraceSettings().trace_endpoint
        tracer = _get_tracer(str(endpoint)) if endpoint is not None else None
    except (SettingsError, ValidationError):
        logger.error(
            "UI configuration is invalid",
            extra={"event": "configuration_invalid", "outcome": "failure"},
        )
        st.error("The assistant is temporarily unavailable.")
        return

    exchange = (
        browser_message(settings.api_timeout_seconds, tracer)
        if settings.browser_messages
        else _local_message(settings, tracer)
    )
    if exchange is None:
        return

    message, result = exchange
    with st.chat_message("user"):
        st.write(message)

    with st.chat_message("assistant"):
        if result is None:
            st.info("Waiting for the assistant…")
            return
        if isinstance(result, ApiClientError):
            st.error(result.user_message)
            if result.code == "authentication_required":
                st.html('<a href="/" target="_self">Reload the page</a>')
            st.caption(f"Request ID: {result.correlation_id}")
            return

        if result.status == "abstained":
            st.info(result.answer)
            return

        st.text(result.answer)
        for citation in result.citations:
            with st.expander(f"[{citation.chunk_id}] {citation.source_id}"):
                st.text(citation.text)
                st.caption(
                    f"Corpus version: {citation.corpus_version} · "
                    f"Markdown lines {citation.start_line} to {citation.end_line} (inclusive)"
                )
                st.link_button("Upstream provenance", str(citation.origin_url))


def _local_message(
    settings: UiSettings, tracer: Tracer | None
) -> tuple[str, MessageResult | ApiClientError] | None:
    """Submit a local single-turn question using the in-process UI HTTP adapter.

    Args:
        settings:
            Base API URL and timeout for the local frontend.
        tracer:
            Optional process tracer for the local request.

    Returns:
        The submitted question and outcome, or None before any submission.
    """
    message = st.chat_input("Ask about the portfolio", max_chars=2048)
    if message is None:
        return None
    client = PortfolioApiClient(settings, tracer=tracer)
    try:
        return message, client.answer_message(message)
    except ApiClientError as error:
        return message, error


run()
