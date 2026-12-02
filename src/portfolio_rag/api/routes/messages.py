"""User-message routes."""

import asyncio
import logging
from collections.abc import Callable, Coroutine
from typing import Annotated, Any, Final

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from portfolio_rag.api.correlation import get_correlation_id
from portfolio_rag.api.dependencies import (
    get_answer_message_service,
    get_current_identity,
)
from portfolio_rag.api.models import ErrorResponse, MessageRequest, MessageResponse
from portfolio_rag.application import AnswerError
from portfolio_rag.application.services import AnswerMessageService
from portfolio_rag.domain import Identity

_MESSAGE_TIMEOUT_SECONDS: Final = 20.0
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
            try:
                async with asyncio.timeout(_MESSAGE_TIMEOUT_SECONDS):
                    return await handle(request)
            except TimeoutError:
                return _message_error(request, "message_timeout", 504)
            except AnswerError as error:
                match error.code:
                    case "provider_timeout":
                        return _message_error(request, error.code, 504)
                    case "invalid_answer":
                        return _message_error(request, error.code, 502)
                    case _:
                        return _message_error(request, error.code, 503)

        return handle_message


router = APIRouter(prefix="/v1/messages", tags=["messages"], route_class=_MessageRoute)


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
    service: Annotated[
        AnswerMessageService | None, Depends(get_answer_message_service)
    ],
    identity: Annotated[Identity, Depends(get_current_identity)],
) -> MessageResponse:
    """Validate and answer one message through the application service.

    Args:
        request:
            Validated message payload for this turn.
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
    result = await service.execute(request.message)
    return MessageResponse(
        status=result.status,
        answer=result.answer,
        citations=result.citations,
        correlation_id=get_correlation_id(),
    )
