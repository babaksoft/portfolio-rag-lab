"""Authentication-session and capability discovery routes."""

from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Response
from fastapi.responses import RedirectResponse

from portfolio_rag.api.dependencies import get_api_settings, get_current_capabilities
from portfolio_rag.api.models import CapabilitiesResponse, ErrorResponse
from portfolio_rag.api.settings import ApiSettings

router = APIRouter(tags=["authentication"])


@router.get(
    "/v1/auth/capabilities",
    response_model=CapabilitiesResponse,
    responses={401: {"model": ErrorResponse}},
)
async def get_capabilities(
    response: Response,
    capabilities: Annotated[CapabilitiesResponse, Depends(get_current_capabilities)],
) -> CapabilitiesResponse:
    """Return the capabilities FastAPI verified for this request.

    Args:
        response:
            HTTP response used to disable caching of per-principal capabilities.
        capabilities:
            Capabilities derived from the authenticated request.

    Returns:
        Flags that the UI can use to offer navigation.
    """
    response.headers["Cache-Control"] = "no-store"
    return capabilities


@router.get("/auth/logout", include_in_schema=False)
async def logout(
    settings: Annotated[ApiSettings, Depends(get_api_settings)],
) -> RedirectResponse:
    """Expire ALB session cookies and redirect through Cognito sign-out.

    Args:
        settings:
            Authentication configuration and approved redirect destination.

    Returns:
        An HTTP 303 to Cognito with session cookie deletions, or to the local root.
    """
    if (
        settings.authentication_mode != "alb_cognito"
        or settings.cognito_domain is None
        or settings.cognito_client_id is None
        or settings.application_url is None
    ):
        return RedirectResponse(url="/", status_code=303)

    query = urlencode(
        {
            "client_id": settings.cognito_client_id,
            "logout_uri": settings.application_url,
        }
    )
    response = RedirectResponse(
        url=f"https://{settings.cognito_domain}/logout?{query}",
        status_code=303,
    )
    for suffix in ("", "-0", "-1", "-2", "-3"):
        response.delete_cookie(
            key=f"AWSELBAuthSessionCookie{suffix}",
            path="/",
            secure=True,
            httponly=True,
            samesite="lax",
        )
    return response
