"""Streamlit entry point for the local walking skeleton."""

import logging

import streamlit as st
from pydantic import ValidationError
from pydantic_settings import SettingsError

from portfolio_rag import configure_structured_logging
from portfolio_rag.ui import ApiClientError, PortfolioApiClient, UiSettings

logger = logging.getLogger(__name__)


def run() -> None:
    """Render the message form and display the backend placeholder."""
    configure_structured_logging(service="portfolio-rag-ui")
    st.set_page_config(page_title="Portfolio Retrieval Lab", page_icon="🔎")
    st.title("Portfolio Retrieval Lab")
    st.caption("Phase 0 walking skeleton — responses are placeholders, not facts.")

    identity_assertion = st.context.headers.get("X-Amzn-Oidc-Data")
    access_token = st.context.headers.get("X-Amzn-Oidc-AccessToken")
    if identity_assertion is not None:
        st.html('<a href="/auth/logout" target="_self">Sign out</a>')

    message = st.chat_input("Ask about the portfolio")
    if message is None:
        return

    with st.chat_message("user"):
        st.write(message)

    with st.chat_message("assistant"):
        try:
            client = PortfolioApiClient(UiSettings())
        except (SettingsError, ValidationError):
            logger.error(
                "UI configuration is invalid",
                extra={"event": "configuration_invalid", "outcome": "failure"},
            )
            st.error("The assistant is temporarily unavailable.")
            return

        try:
            result = client.answer_message(
                message,
                identity_assertion=identity_assertion,
                access_token=access_token,
            )
        except ApiClientError as error:
            st.error(error.user_message)
            return
        st.warning(result.answer)


run()
