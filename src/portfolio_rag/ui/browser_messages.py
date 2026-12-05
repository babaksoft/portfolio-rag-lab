"""Submit production messages through the browser's authenticated HTTP session."""

from uuid import uuid4

import streamlit as st
from opentelemetry.trace import Span, SpanKind, Tracer, set_span_in_context
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from pydantic import BaseModel, ConfigDict, Field

from portfolio_rag import record_span_outcome
from portfolio_rag.ui.api_client import ApiClientError, MessageResult, _resolve_reply

_PROMPT_KEY = "browser_message_prompt"
_EXCHANGE_KEY = "browser_message_exchange"
_COMPONENT_KEY = "browser_message_response"

_dispatch_message = st.components.v2.component(
    "portfolio_message_transport",
    js="""
    const sent = new WeakMap();

    async function send(data) {
        const headers = {
            "Content-Type": "application/json",
            "X-Correlation-ID": data.correlation_id,
        };
        if (data.traceparent) headers.traceparent = data.traceparent;
        try {
            const response = await fetch("/v1/messages", {
                method: "POST",
                credentials: "same-origin",
                mode: "same-origin",
                redirect: "manual",
                headers,
                body: JSON.stringify({message: data.message}),
                signal: AbortSignal.timeout(data.timeout_ms),
            });
            return {
                status: response.type === "opaqueredirect" ? 401 : response.status,
                body: response.ok ? await response.json().catch(() => null) : null,
            };
        } catch {
            return {status: null, body: null};
        }
    }

    export default function ({data, parentElement, setTriggerValue}) {
        if (sent.get(parentElement) === data.correlation_id) return;
        sent.set(parentElement, data.correlation_id);
        void send(data).then(reply => setTriggerValue("reply", {
            ...reply, correlation_id: data.correlation_id,
        }));
    }
    """,
)


class _BrowserExchange(BaseModel):
    """Keep one message pending or ready to render across Streamlit reruns.

    Attributes:
        message:
            Submitted single-turn question.
        correlation_id:
            Identifier passed to the message API and required in its reply.
        span:
            UI transport span held open until the browser delivers a reply.
        outcome:
            Validated result or safe failure, with None while awaiting the browser.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    message: str = Field(description="Question displayed and sent to the message API.")
    correlation_id: str = Field(description="Identifier for this single submission.")
    span: Span | None = Field(description="Open UI trace span when tracing is enabled.")
    outcome: MessageResult | ApiClientError | None = Field(
        default=None, description="Reply after API validation, or None while pending."
    )


def browser_message(
    timeout_seconds: float, tracer: Tracer | None
) -> tuple[str, MessageResult | ApiClientError | None] | None:
    """Render the production prompt and obtain the single browser request's result.

    Args:
        timeout_seconds:
            Maximum time the browser waits for the API, in seconds.
        tracer:
            Process tracer used to correlate the browser and API work, if configured.

    Returns:
        The submitted question and its outcome, or None before any submission.
    """
    exchange: _BrowserExchange | None = st.session_state.get(_EXCHANGE_KEY)
    pending = exchange is not None and exchange.outcome is None
    st.chat_input(
        "Ask about the portfolio",
        max_chars=2048,
        disabled=pending,
        key=_PROMPT_KEY,
        on_submit=_start_message,
        args=(tracer,),
    )
    if exchange is None:
        return None
    if pending:
        headers: dict[str, str] = {}
        if exchange.span is not None:
            TraceContextTextMapPropagator().inject(
                headers, context=set_span_in_context(exchange.span)
            )
        _dispatch_message(
            key=_COMPONENT_KEY,
            data={
                "message": exchange.message,
                "correlation_id": exchange.correlation_id,
                "timeout_ms": round(timeout_seconds * 1000),
                "traceparent": headers.get("traceparent"),
            },
            on_reply_change=_finish_message,
        )
    return exchange.message, exchange.outcome


def _start_message(tracer: Tracer | None) -> None:
    """Assign a request ID and begin tracing a submitted browser message.

    Args:
        tracer:
            Optional process tracer used to start the transport span.
    """
    current: _BrowserExchange | None = st.session_state.get(_EXCHANGE_KEY)
    if current is not None and current.outcome is None:
        return
    correlation_id = str(uuid4())
    span = None
    if tracer is not None:
        span = tracer.start_span(
            "submit message",
            kind=SpanKind.CLIENT,
            attributes={"correlation_id": correlation_id},
            record_exception=False,
            set_status_on_exception=False,
        )
    st.session_state[_EXCHANGE_KEY] = _BrowserExchange(
        message=st.session_state[_PROMPT_KEY], correlation_id=correlation_id, span=span
    )


def _finish_message() -> None:
    """Validate the reply from the browser and close its transport span."""
    exchange: _BrowserExchange = st.session_state[_EXCHANGE_KEY]
    reply: object = st.session_state[_COMPONENT_KEY].get("reply")
    if (
        exchange.outcome is not None
        or not isinstance(reply, dict)
        or reply.get("correlation_id") != exchange.correlation_id
    ):
        return
    raw_status = reply.get("status")
    status = raw_status if type(raw_status) is int else None
    outcome: MessageResult | ApiClientError
    try:
        outcome = _resolve_reply(status, reply.get("body"), exchange.correlation_id)
    except ApiClientError as error:
        outcome = error
    if exchange.span is not None:
        if status is not None:
            exchange.span.set_attribute("http.response.status_code", status)
        if isinstance(outcome, ApiClientError):
            record_span_outcome(exchange.span, "failure", error_code=outcome.code)
        else:
            record_span_outcome(exchange.span, "success")
        exchange.span.end()
    st.session_state[_EXCHANGE_KEY] = exchange.model_copy(
        update={"outcome": outcome, "span": None}
    )
