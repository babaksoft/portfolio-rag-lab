"""User-message routes."""

import asyncio
import logging
from collections.abc import Callable, Coroutine
from typing import Annotated, Any, Final, cast

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from portfolio_rag.api.correlation import get_correlation_id
from portfolio_rag.api.dependencies import (
    get_answer_message_service,
    get_reviewer_identity,
)
from portfolio_rag.api.models import ErrorResponse, MessageRequest, MessageResponse
from portfolio_rag.application import AnswerError, AnswerExecution
from portfolio_rag.application.services import (
    AnswerMessageService,
    RecordQaAttemptService,
)
from portfolio_rag.domain import Identity

_MESSAGE_TIMEOUT_SECONDS: Final = 20.0
_QA_WRITE_TIMEOUT_SECONDS: Final = 0.250
_RESPONSE_MARGIN_SECONDS: Final = 0.025
logger = logging.getLogger(__name__)


class _MessageRoute(APIRoute):
    """Bound the message request, including authentication and body validation."""

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        """Wrap the message handler with a total deadline and safe error mapping.

        Returns:
            Handler that produces a correlated error for expected answer failures.
        """
        handle = super().get_route_handler()

        async def handle_message(request: Request) -> Response:
            """Dispatch the authenticated request within its time budget.

            Args:
                request:
                    Incoming message request.

            Returns:
                The message result or a bounded error response.
            """
            deadline = asyncio.get_running_loop().time() + _MESSAGE_TIMEOUT_SECONDS
            try:
                async with asyncio.timeout_at(deadline):
                    response = await handle(request)
            except TimeoutError:
                return _message_error(request, "message_timeout", 504)
            except AnswerError as error:
                match error.code:
                    case "provider_timeout":
                        response = _message_error(request, error.code, 504)
                    case "invalid_answer":
                        response = _message_error(request, error.code, 502)
                    case _:
                        response = _message_error(request, error.code, 503)
            await _persist_attempt(request, deadline)
            return response

        return handle_message


router = APIRouter(prefix="/v1/messages", tags=["messages"], route_class=_MessageRoute)


async def _persist_attempt(request: Request, deadline: float) -> None:
    """Spend only the remaining request budget on best-effort diagnostics.

    Args:
        request:
            Request carrying the completed execution, if any.
        deadline:
            Endpoint deadline on the event loop's monotonic clock.
    """
    writer = cast(
        RecordQaAttemptService | None, request.app.state.record_qa_attempt_service
    )
    capture = cast(
        tuple[str, AnswerExecution] | None, getattr(request.state, "qa_capture", None)
    )
    if writer is None or capture is None:
        return

    now = asyncio.get_running_loop().time()
    write_deadline = min(
        now + _QA_WRITE_TIMEOUT_SECONDS, deadline - _RESPONSE_MARGIN_SECONDS
    )
    if write_deadline <= now:
        error_code = "qa_write_budget_exhausted"
    else:
        try:
            async with asyncio.timeout_at(write_deadline):
                await writer.execute(
                    *capture,
                    correlation_id=get_correlation_id(),
                    trace_id=cast(str | None, request.state.trace_id),
                )
        except TimeoutError:
            error_code = "qa_write_timeout"
        except Exception:
            error_code = "qa_write_failed"
        else:
            return

    logger.warning(
        "Q&A diagnostics write did not complete",
        extra={
            "event": "qa_attempt_write_failed",
            "error_code": error_code,
            "outcome": "failure",
        },
    )


def _message_error(request: Request, code: str, status: int) -> JSONResponse:
    """Log the failure category and return safe correlated diagnostics.

    Args:
        request:
            Request on which to record the bounded failure category.
        code:
            Stable code for the message failure.
        status:
            HTTP status for the failure.

    Returns:
        Safe correlated HTTP error response.
    """
    request.state.message_error_code = code
    logger.warning(
        "Message request failed",
        extra={"event": "message_failed", "error_code": code, "outcome": "failure"},
    )
    error = ErrorResponse(
        code=code,
        message="The assistant could not complete this request.",
        correlation_id=get_correlation_id(),
    )
    return JSONResponse(status_code=status, content=error.model_dump(mode="json"))


@router.post(
    "",
    response_model=MessageResponse,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    },
)
async def answer_message(
    request: MessageRequest,
    http_request: Request,
    service: Annotated[
        AnswerMessageService | None, Depends(get_answer_message_service)
    ],
    identity: Annotated[Identity, Depends(get_reviewer_identity)],
) -> MessageResponse:
    """Validate and answer one message through the application service.

    Args:
        request:
            Validated message payload for this turn.
        http_request:
            Request used to carry the classified execution to the route wrapper.
        service:
            Application service that answers the message, when configured.
        identity:
            Identity resolved by FastAPI before the handler runs.

    Returns:
        The answer outcome, citations, and current request correlation ID.

    Raises:
        AnswerError:
            The serving dependencies are missing or the answer attempt failed.
    """
    if service is None:
        raise AnswerError("provider_unavailable")
    if http_request.app.state.record_qa_attempt_service is None:
        result = await service.execute(request.message)
    else:
        captures: list[AnswerExecution] = []
        try:
            result = await service.execute(request.message, capture=captures.append)
        finally:
            if captures:
                http_request.state.qa_capture = (request.message, captures[0])
    return MessageResponse(
        status=result.status,
        answer=result.answer,
        citations=result.citations,
        correlation_id=get_correlation_id(),
    )
