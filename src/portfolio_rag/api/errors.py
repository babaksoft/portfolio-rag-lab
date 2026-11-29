"""Safe HTTP error translation for the API boundary."""

from fastapi import Request
from fastapi.responses import JSONResponse

from portfolio_rag.api.correlation import get_correlation_id
from portfolio_rag.api.models import ErrorResponse


class AccessDeniedError(Exception):
    """Represent a safe authentication or authorization failure.

    Attributes:
        status_code:
            HTTP status for the denial, normally 401 or 403.
        code:
            Stable machine-readable error category.
        message:
            User-facing explanation safe to send in the response.
    """

    def __init__(self, *, status_code: int, code: str, message: str) -> None:
        """Initialize the bounded HTTP error representation.

        Args:
            status_code:
                HTTP status to send.
            code:
                Stable error code to send in the response body.
            message:
                User-facing explanation of the denial.
        """
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


async def handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    """Translate validation details into a stable user-safe response.

    Args:
        request:
            Request passed by FastAPI and discarded.
        exc:
            Validation error whose details are suppressed.

    Returns:
        HTTP 422 with a generic message and the active correlation ID.
    """
    del request, exc

    error = ErrorResponse(
        code="invalid_request",
        message="The request payload is invalid.",
        correlation_id=get_correlation_id(),
    )
    return JSONResponse(status_code=422, content=error.model_dump(mode="json"))


async def handle_access_denied(request: Request, exc: Exception) -> JSONResponse:
    """Translate access failures without exposing credential diagnostics.

    Args:
        request:
            Request passed by FastAPI and discarded.
        exc:
            Access denial carrying a safe status, code, and message.

    Returns:
        JSON error response containing the denial and active correlation ID.

    Raises:
        TypeError:
            The exception is not an AccessDeniedError.
    """
    del request
    if not isinstance(exc, AccessDeniedError):
        raise TypeError("handle_access_denied received an unexpected exception")

    error = ErrorResponse(
        code=exc.code,
        message=exc.message,
        correlation_id=get_correlation_id(),
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=error.model_dump(mode="json"),
    )
