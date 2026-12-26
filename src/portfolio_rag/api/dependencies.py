"""FastAPI dependency accessors for composed application objects."""

import logging
from typing import Annotated, cast
from uuid import UUID

from fastapi import Depends, Header, Request

from portfolio_rag.api.errors import AccessDeniedError
from portfolio_rag.api.models import CapabilitiesResponse
from portfolio_rag.api.readiness import ReadinessProbe
from portfolio_rag.api.settings import OPERATORS_GROUP, ApiSettings
from portfolio_rag.application import (
    AuthenticationError,
    IdentityResolver,
    IdentityVerifier,
    SigningKeyError,
)
from portfolio_rag.application.services import AnswerMessageService
from portfolio_rag.domain import AuthenticatedPrincipal, Identity

logger = logging.getLogger(__name__)

_LOCAL_SUBJECT = "local-development"


def get_api_settings(request: Request) -> ApiSettings:
    """Return settings installed by the API composition root.

    Args:
        request:
            Request carrying the configured application state.

    Returns:
        Settings for the application handling the request.
    """
    return cast(ApiSettings, request.app.state.settings)


async def get_answer_message_service(request: Request) -> AnswerMessageService | None:
    """Return the message service installed by the API composition root.

    Args:
        request:
            Request carrying the configured application state.

    Returns:
        The message use case registered at startup.
    """
    return cast(AnswerMessageService | None, request.app.state.answer_message_service)


def get_readiness_probe(request: Request) -> ReadinessProbe:
    """Return the required-dependency probe installed at composition.

    Args:
        request:
            Request carrying the configured application state.

    Returns:
        The registered probe for the application's required dependencies.
    """
    return cast(ReadinessProbe, request.app.state.readiness_probe)


async def get_current_principal(
    request: Request,
    identity_assertion: str | None = Header(default=None, alias="X-Amzn-Oidc-Data"),
    access_token: str | None = Header(default=None, alias="X-Amzn-Oidc-AccessToken"),
) -> AuthenticatedPrincipal:
    """Verify request credentials or use the configured local role.

    Args:
        request:
            Request carrying authentication settings and services.
        identity_assertion:
            Signed ALB assertion from the request header, if present.
        access_token:
            Signed Cognito access token from the request header, if present.

    Returns:
        Verified principal with group memberships for this request.

    Raises:
        AccessDeniedError:
            Required credentials are missing or invalid.
    """
    settings = get_api_settings(request)
    if settings.authentication_mode == "disabled":
        local_groups = {
            "reviewer": frozenset({settings.authorized_group}),
            "operator": frozenset({OPERATORS_GROUP}),
            "both": frozenset({settings.authorized_group, OPERATORS_GROUP}),
        }
        return AuthenticatedPrincipal(
            external_subject=_LOCAL_SUBJECT, groups=local_groups[settings.local_role]
        )

    if identity_assertion is None or access_token is None:
        logger.warning(
            "Authentication credentials missing",
            extra={
                "event": "authentication_missing",
                "error_code": "authentication_required",
            },
        )
        raise AccessDeniedError(
            status_code=401,
            code="authentication_required",
            message="Authentication is required.",
        )

    verifier = cast(IdentityVerifier, request.app.state.identity_verifier)
    try:
        return await verifier.verify(identity_assertion, access_token)
    except AuthenticationError as error:
        logger.warning(
            "Authentication verification failed",
            extra={
                "event": "authentication_failed",
                "error_code": (
                    error.error_code
                    if isinstance(error, SigningKeyError)
                    else "invalid_authentication"
                ),
            },
        )
        raise AccessDeniedError(
            status_code=401,
            code="invalid_authentication",
            message="Authentication could not be verified.",
        ) from error


async def get_current_capabilities(
    request: Request,
    principal: Annotated[AuthenticatedPrincipal, Depends(get_current_principal)],
) -> CapabilitiesResponse:
    """Compute allowed product operations for the current principal.

    Args:
        request:
            Request carrying the group configuration for chat.
        principal:
            Principal with verified or locally simulated groups.

    Returns:
        Capabilities derived from the principal's group memberships.
    """
    settings = get_api_settings(request)
    return CapabilitiesResponse(
        can_chat=settings.authorized_group in principal.groups,
        can_view_diagnostics=OPERATORS_GROUP in principal.groups,
    )


def _access_denied() -> AccessDeniedError:
    """Log an authorization denial and prepare its safe API error.

    Returns:
        A generic HTTP 403 error for a missing capability.
    """
    logger.warning(
        "Authorization verification failed",
        extra={"event": "authorization_denied", "error_code": "access_denied"},
    )
    return AccessDeniedError(
        status_code=403,
        code="access_denied",
        message="This account is not authorized.",
    )


async def require_diagnostics_access(
    capabilities: Annotated[CapabilitiesResponse, Depends(get_current_capabilities)],
) -> None:
    """Require the diagnostics capability for a protected API route.

    Args:
        capabilities:
            Capabilities derived from the authenticated request.

    Raises:
        AccessDeniedError:
            The principal cannot view diagnostics.
    """
    if not capabilities.can_view_diagnostics:
        raise _access_denied()


async def get_reviewer_identity(
    request: Request,
    principal: Annotated[AuthenticatedPrincipal, Depends(get_current_principal)],
    capabilities: Annotated[CapabilitiesResponse, Depends(get_current_capabilities)],
) -> Identity:
    """Authorize chat before resolving the stable internal identity.

    Args:
        request:
            Request carrying the authentication mode and identity resolver.
        principal:
            Principal with verified or locally simulated groups.
        capabilities:
            Capabilities derived from the authenticated request.

    Returns:
        Resolved identity or the fixed local development identity.

    Raises:
        AccessDeniedError:
            The principal cannot submit chat requests.
    """
    if not capabilities.can_chat:
        raise _access_denied()
    if get_api_settings(request).authentication_mode == "disabled":
        return Identity(id=UUID(int=0), external_subject=_LOCAL_SUBJECT)

    resolver = cast(IdentityResolver, request.app.state.identity_resolver)
    return await resolver.execute(principal)
