"""Exercise HTTP routes, authentication, and request logging through ASGI."""

import json
from uuid import UUID

import httpx
import pytest

from portfolio_rag.api import ApiSettings
from portfolio_rag.application import (
    AuthenticationError,
    AuthorizationError,
    IdentityResolver,
    IdentityVerifier,
)
from portfolio_rag.composition import create_app
from portfolio_rag.domain import AuthenticatedPrincipal, Identity

pytestmark = [pytest.mark.anyio, pytest.mark.parametrize("anyio_backend", ["asyncio"])]


class _ReadinessProbe:
    """Report a fixed database readiness state for API tests."""

    def __init__(self, ready: bool) -> None:
        """Set the state returned by the probe.

        Args:
            ready:
                Whether the database should appear ready.
        """
        self._ready = ready

    async def is_ready(self) -> bool:
        """Return the configured readiness state.

        Returns:
            True if the fixture configured the database as ready.
        """
        return self._ready


def _api_client(
    *,
    database_ready: bool = True,
    settings: ApiSettings | None = None,
    identity_verifier: IdentityVerifier | None = None,
    identity_resolver: IdentityResolver | None = None,
    raise_app_exceptions: bool = True,
) -> httpx.AsyncClient:
    """Create an in-process API client with injectable dependencies.

    Args:
        database_ready:
            Readiness state reported by the database probe.
        settings:
            API configuration override, if supplied.
        identity_verifier:
            Credential verifier override, if supplied.
        identity_resolver:
            Identity resolver override, if supplied.
        raise_app_exceptions:
            Whether the transport should propagate unhandled exceptions.

    Returns:
        An async client that sends requests directly to the ASGI application.
    """
    app = create_app(
        settings=settings,
        readiness_probe=_ReadinessProbe(database_ready),
        identity_verifier=identity_verifier,
        identity_resolver=identity_resolver,
    )
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=raise_app_exceptions)
    return httpx.AsyncClient(transport=transport, base_url="http://testserver")


class _IdentityVerifier:
    """Simulate credential verification and capture its inputs.

    Attributes:
        credentials:
            The latest assertion and access token, or None until verification.
    """

    def __init__(self, failure: Exception | None = None) -> None:
        """Initialize credential capture and optional failure simulation.

        Args:
            failure:
                Exception to raise on verification, if supplied.
        """
        self._failure = failure
        self.credentials: tuple[str, str] | None = None

    async def verify(
        self, identity_assertion: str, access_token: str
    ) -> AuthenticatedPrincipal:
        """Record both credentials and return a fixed reviewer on success.

        Args:
            identity_assertion:
                Assertion to capture for later assertions.
            access_token:
                Access token to capture alongside the assertion.

        Returns:
            Synthetic authenticated reviewer when no failure is configured.

        Raises:
            Exception:
                The configured verification failure, if supplied.
        """
        self.credentials = (identity_assertion, access_token)
        if self._failure is not None:
            raise self._failure
        return AuthenticatedPrincipal(
            external_subject="stable-subject",
            email="reviewer@example.com",
        )


class _IdentityResolver:
    """Simulate internal identity resolution for an authenticated reviewer.

    Attributes:
        principal:
            The latest principal received, or None before resolution.
    """

    def __init__(self) -> None:
        """Initialize principal capture before the first resolution."""
        self.principal: AuthenticatedPrincipal | None = None

    async def execute(self, principal: AuthenticatedPrincipal) -> Identity:
        """Capture the principal and associate it with a fixed internal ID.

        Args:
            principal:
                Verified principal to capture.

        Returns:
            Identity with a fixed UUID and the supplied principal's subject and email.
        """
        self.principal = principal
        return Identity(
            id=UUID("11111111-1111-1111-1111-111111111111"),
            external_subject=principal.external_subject,
            email=principal.email,
        )


def _authenticated_settings() -> ApiSettings:
    """Build API settings with synthetic ALB and Cognito trust anchors.

    Returns:
        Settings enabling the ALB/Cognito authentication path.
    """
    return ApiSettings(
        authentication_mode="alb_cognito",
        alb_arn="arn:aws:elasticloadbalancing:us-east-1:123456789012:loadbalancer/app/test/1",
        cognito_user_pool_id="us-east-1_example",
        cognito_client_id="client-id",
        cognito_domain="portfolio-rag.auth.us-east-1.amazoncognito.com",
        application_url="https://portfolio.example.com/signed-out",
    )


async def test_message_crosses_api_boundary_with_correlation_id() -> None:
    """Verify that the placeholder response carries the request correlation ID."""
    async with _api_client() as client:
        response = await client.post(
            "/v1/messages",
            json={"message": "What did you build?"},
            headers={"X-Correlation-ID": "test-correlation"},
        )

    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == "test-correlation"
    assert response.json() == {
        "answer": (
            "Placeholder response: portfolio retrieval is not implemented yet, "
            "so this is not a factual answer."
        ),
        "is_placeholder": True,
        "correlation_id": "test-correlation",
    }


async def test_request_log_is_structured_correlated_and_content_free(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify that structured request logs carry correlation and omit the message.

    Args:
        capsys:
            Fixture used to read the structured records from stderr.
    """
    async with _api_client() as client:
        response = await client.post(
            "/v1/messages",
            json={"message": "private portfolio question"},
            headers={"X-Correlation-ID": "logged-correlation"},
        )

    records = [json.loads(line) for line in capsys.readouterr().err.splitlines()]
    request_record = next(
        record for record in records if record["event"] == "request_completed"
    )
    assert response.status_code == 200
    assert request_record["service"] == "portfolio-rag-api"
    assert request_record["correlation_id"] == "logged-correlation"
    assert request_record["http_path"] == "/v1/messages"
    assert request_record["http_status"] == 200
    assert "private portfolio question" not in json.dumps(records)


async def test_malformed_message_returns_bounded_error() -> None:
    """Verify that blank messages yield a correlated validation error."""
    async with _api_client() as client:
        response = await client.post("/v1/messages", json={"message": "   "})

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert response.json()["message"] == "The request payload is invalid."
    assert response.json()["correlation_id"]
    assert "input" not in response.text


async def test_unsafe_incoming_correlation_id_is_replaced() -> None:
    """Verify that the response consistently uses a replacement correlation ID."""
    async with _api_client() as client:
        response = await client.post(
            "/v1/messages",
            json={"message": "Hello"},
            headers={"X-Correlation-ID": "unsafe user content"},
        )

    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] != "unsafe user content"
    assert response.json()["correlation_id"] == response.headers["X-Correlation-ID"]


async def test_health_endpoints_report_process_health() -> None:
    """Verify that both health endpoints report a healthy API service."""
    for path in ("/health/live", "/health/ready"):
        async with _api_client() as client:
            response = await client.get(path)
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "service": "portfolio-rag-api"}


async def test_failed_readiness_does_not_change_liveness() -> None:
    """Verify that database failure leaves the API live while it is unready."""
    async with _api_client(database_ready=False) as client:
        readiness_response = await client.get("/health/ready")
    async with _api_client(database_ready=False) as client:
        liveness_response = await client.get("/health/live")

    assert readiness_response.status_code == 503
    assert readiness_response.json() == {
        "status": "unavailable",
        "service": "portfolio-rag-api",
    }
    assert liveness_response.status_code == 200
    assert liveness_response.json()["status"] == "ok"


async def test_protected_message_requires_both_credentials() -> None:
    """Verify that a protected message without credentials is rejected."""
    async with _api_client(
        settings=_authenticated_settings(),
        identity_verifier=_IdentityVerifier(),
        identity_resolver=_IdentityResolver(),
    ) as client:
        response = await client.post("/v1/messages", json={"message": "Hello"})

    assert response.status_code == 401
    assert response.json()["code"] == "authentication_required"


async def test_protected_message_resolves_verified_internal_identity(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify that the verified reviewer reaches identity resolution and logs.

    Args:
        capsys:
            Fixture used to read authentication and resolution logs.
    """
    verifier = _IdentityVerifier()
    resolver = _IdentityResolver()
    async with _api_client(
        settings=_authenticated_settings(),
        identity_verifier=verifier,
        identity_resolver=resolver,
    ) as client:
        response = await client.post(
            "/v1/messages",
            json={"message": "Hello"},
            headers={
                "X-Correlation-ID": "authenticated-correlation",
                "X-Amzn-Oidc-Data": "signed-edge-assertion",
                "X-Amzn-Oidc-AccessToken": "signed-access-token",
            },
        )

    assert response.status_code == 200
    assert verifier.credentials == ("signed-edge-assertion", "signed-access-token")
    assert resolver.principal is not None
    assert resolver.principal.external_subject == "stable-subject"
    records = [json.loads(line) for line in capsys.readouterr().err.splitlines()]
    for event in ("authentication_verified", "identity_resolved"):
        record = next(item for item in records if item["event"] == event)
        assert record["correlation_id"] == "authenticated-correlation"


async def test_invalid_or_unauthorized_credentials_fail_safely() -> None:
    """Verify distinct authentication and authorization statuses with safe bodies."""
    for failure, expected_status in (
        (AuthenticationError("forged"), 401),
        (AuthorizationError("not a reviewer"), 403),
    ):
        verifier = _IdentityVerifier(failure)
        async with _api_client(
            settings=_authenticated_settings(),
            identity_verifier=verifier,
            identity_resolver=_IdentityResolver(),
        ) as client:
            response = await client.post(
                "/v1/messages",
                json={"message": "Hello"},
                headers={
                    "X-Amzn-Oidc-Data": "signed-edge-assertion",
                    "X-Amzn-Oidc-AccessToken": "signed-access-token",
                },
            )

        assert response.status_code == expected_status
        assert verifier.credentials == ("signed-edge-assertion", "signed-access-token")
        assert "forged" not in response.text
        assert "not a reviewer" not in response.text


class _FailingIdentityResolver:
    """Simulate a backend identity lookup failure with a private diagnostic."""

    async def execute(self, principal: AuthenticatedPrincipal) -> Identity:
        """Raise the simulated database error for any principal.

        Args:
            principal:
                Principal passed to the failing resolver and discarded.

        Raises:
            RuntimeError:
                Always raised to simulate a private database failure.
        """
        del principal
        raise RuntimeError("database password must stay private")


async def test_unexpected_failure_returns_bounded_correlated_error() -> None:
    """Verify that resolver failure yields a generic, correlated server error."""
    verifier = _IdentityVerifier()
    async with _api_client(
        settings=_authenticated_settings(),
        identity_verifier=verifier,
        identity_resolver=_FailingIdentityResolver(),
        raise_app_exceptions=False,
    ) as client:
        response = await client.post(
            "/v1/messages",
            json={"message": "Hello"},
            headers={
                "X-Correlation-ID": "failure-correlation",
                "X-Amzn-Oidc-Data": "signed-edge-assertion",
                "X-Amzn-Oidc-AccessToken": "signed-access-token",
            },
        )

    assert response.status_code == 500
    assert verifier.credentials == ("signed-edge-assertion", "signed-access-token")
    assert response.json() == {
        "code": "internal_error",
        "message": "The request could not be completed.",
        "correlation_id": "failure-correlation",
    }
    assert "database password" not in response.text


async def test_logout_expires_alb_cookie_shards_and_uses_cognito() -> None:
    """Verify that logout expires all session cookie shards and redirects to Cognito."""
    async with _api_client(
        settings=_authenticated_settings(),
        identity_verifier=_IdentityVerifier(),
        identity_resolver=_IdentityResolver(),
    ) as client:
        response = await client.get("/auth/logout")

    assert response.status_code == 303
    assert response.headers["location"].startswith(
        "https://portfolio-rag.auth.us-east-1.amazoncognito.com/logout?"
    )
    assert (
        "logout_uri=https%3A%2F%2Fportfolio.example.com%2Fsigned-out"
        in (response.headers["location"])
    )
    cookies = response.headers.get_list("set-cookie")
    assert len(cookies) == 5
    assert all("Max-Age=0" in cookie for cookie in cookies)
