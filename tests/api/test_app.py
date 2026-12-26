"""Exercise HTTP routes, authentication, and request logging through ASGI."""

import asyncio
import json
from unittest.mock import AsyncMock, Mock
from uuid import UUID

import httpx
import pytest
from fastapi import Depends

from portfolio_rag.api import ApiSettings
from portfolio_rag.api.dependencies import require_diagnostics_access
from portfolio_rag.application import (
    AnswerMessageResult,
    AuthenticationError,
    IdentityResolver,
    IdentityVerifier,
    IndexSpecification,
    QaAttempt,
    RetrievalConfiguration,
    RetrievalResult,
    SigningKeyError,
)
from portfolio_rag.application.services import (
    AnswerMessageService,
    RecordQaAttemptService,
)
from portfolio_rag.composition import create_app
from portfolio_rag.domain import (
    AuthenticatedPrincipal,
    Identity,
    IdentityStoreUnavailableError,
)

pytestmark = [pytest.mark.anyio, pytest.mark.parametrize("anyio_backend", ["asyncio"])]


async def _stall_write(_attempt: QaAttempt) -> None:
    """Wait for the route's diagnostics deadline to cancel a write.

    Args:
        _attempt:
            Attempt passed by the recording service.
    """
    await asyncio.Event().wait()


@pytest.mark.parametrize("write_times_out", [False, True])
async def test_failed_attempt_write_preserves_response(
    write_times_out: bool, capsys: pytest.CaptureFixture[str]
) -> None:
    """Return the normal answer and record a safe warning when diagnostics fail.

    Args:
        write_times_out:
            Whether the writer stalls until its deadline or raises immediately.
        capsys:
            Fixture used to read structured API logs.
    """
    index = IndexSpecification(
        corpus_version="a" * 64, chunking_revision="test", embedding_model="fake"
    )
    retrieval = Mock(
        configuration=RetrievalConfiguration(),
        execute=AsyncMock(return_value=RetrievalResult(index=index, evidence=())),
    )
    save = AsyncMock(
        side_effect=_stall_write if write_times_out else RuntimeError("private content")
    )
    app = create_app(
        settings=ApiSettings(  # type: ignore[call-arg]
            _env_file=None, authentication_mode="disabled"
        ),
        readiness_probe=_ReadinessProbe(True),
        answer_message_service=AnswerMessageService(retrieval, Mock()),
        record_qa_attempt_service=RecordQaAttemptService(Mock(save=save)),
    )
    app.state.tracer = None
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.post(
            "/v1/messages", json={"message": "private question"}
        )

    assert response.status_code == 200
    assert response.json()["status"] == "abstained"
    assert save.await_count == 1
    assert save.await_args is not None
    (attempt,) = save.await_args.args
    assert attempt.correlation_id == response.json()["correlation_id"]
    assert attempt.trace_id is None
    assert attempt.execution.abstention_reason == "no_hits"
    logs = capsys.readouterr().err
    warning = next(
        record
        for record in map(json.loads, logs.splitlines())
        if record["event"] == "qa_attempt_write_failed"
    )
    assert warning["error_code"] == (
        "qa_write_timeout" if write_times_out else "qa_write_failed"
    )
    assert warning["correlation_id"] == attempt.correlation_id
    assert "private" not in logs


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


async def _diagnostics_probe() -> None:
    """Provide an empty response behind the diagnostics dependency in tests."""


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
    answer_service = Mock(
        execute=AsyncMock(
            return_value=AnswerMessageResult(
                status="abstained",
                answer="The evidence is insufficient.",
                citations=(),
            )
        )
    )
    app = create_app(
        settings=settings,
        answer_message_service=answer_service,
        readiness_probe=_ReadinessProbe(database_ready),
        identity_verifier=identity_verifier,
        identity_resolver=identity_resolver,
    )
    app.add_api_route(
        "/diagnostics-probe",
        _diagnostics_probe,
        status_code=204,
        dependencies=[Depends(require_diagnostics_access)],
    )
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=raise_app_exceptions)
    return httpx.AsyncClient(transport=transport, base_url="http://testserver")


class _IdentityVerifier:
    """Simulate credential verification and capture its inputs.

    Attributes:
        credentials:
            The latest assertion and access token, or None until verification.
    """

    def __init__(
        self,
        failure: Exception | None = None,
        *,
        groups: frozenset[str] = frozenset({"reviewers"}),
    ) -> None:
        """Initialize credential capture and optional failure simulation.

        Args:
            failure:
                Exception to raise on verification, if supplied.
            groups:
                Memberships to include on the verified principal.
        """
        self._failure = failure
        self._groups = groups
        self.credentials: tuple[str, str] | None = None

    async def verify(
        self, identity_assertion: str, access_token: str
    ) -> AuthenticatedPrincipal:
        """Record both credentials and return the configured principal.

        Args:
            identity_assertion:
                Assertion to capture for later assertions.
            access_token:
                Access token to capture alongside the assertion.

        Returns:
            Synthetic authenticated principal when no failure is configured.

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
            groups=self._groups,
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
    """Verify that the message response carries the request correlation ID."""
    async with _api_client() as client:
        response = await client.post(
            "/v1/messages",
            json={"message": "What did you build?"},
            headers={"X-Correlation-ID": "test-correlation"},
        )

    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == "test-correlation"
    assert response.json() == {
        "status": "abstained",
        "answer": "The evidence is insufficient.",
        "citations": [],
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


@pytest.mark.parametrize(
    ("groups", "can_chat", "can_view_diagnostics"),
    [
        ({"reviewers"}, True, False),
        ({"operators"}, False, True),
        ({"reviewers", "operators"}, True, True),
        ({"other-group"}, False, False),
    ],
)
async def test_cognito_capabilities_and_route_access(
    groups: set[str],
    can_chat: bool,
    can_view_diagnostics: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Derive route permissions independently from verified group membership.

    Args:
        groups:
            Memberships from the verified principal.
        can_chat:
            Whether the principal should be able to submit a question.
        can_view_diagnostics:
            Whether the principal should be able to read diagnostics.
        monkeypatch:
            Fixture used to enable local simulation while in Cognito mode.
    """
    monkeypatch.setenv("PORTFOLIO_RAG_API_LOCAL_ROLE", "both")
    resolver = _IdentityResolver()
    headers = {
        "X-Amzn-Oidc-Data": "signed-edge-assertion",
        "X-Amzn-Oidc-AccessToken": "signed-access-token",
    }
    async with _api_client(
        settings=_authenticated_settings(),
        identity_verifier=_IdentityVerifier(groups=frozenset(groups)),
        identity_resolver=resolver,
    ) as client:
        missing_credentials = await client.get("/v1/auth/capabilities")
        capabilities = await client.get("/v1/auth/capabilities", headers=headers)
        diagnostics = await client.get("/diagnostics-probe", headers=headers)
        assert resolver.principal is None

        chat = await client.post(
            "/v1/messages", json={"message": "Hello"}, headers=headers
        )

    assert missing_credentials.status_code == 401
    assert missing_credentials.json()["code"] == "authentication_required"
    assert capabilities.status_code == 200
    assert capabilities.headers["Cache-Control"] == "no-store"
    assert capabilities.json() == {
        "can_chat": can_chat,
        "can_view_diagnostics": can_view_diagnostics,
    }
    assert diagnostics.status_code == (204 if can_view_diagnostics else 403)
    if not can_view_diagnostics:
        assert diagnostics.json()["code"] == "access_denied"
    assert chat.status_code == (200 if can_chat else 403)
    if not can_chat:
        assert chat.json()["code"] == "access_denied"
    assert (resolver.principal is not None) == can_chat


@pytest.mark.parametrize(
    ("role", "can_chat", "can_view_diagnostics"),
    [
        (None, True, False),
        ("reviewer", True, False),
        ("operator", False, True),
        ("both", True, True),
    ],
)
async def test_local_capabilities_and_route_access(
    role: str | None,
    can_chat: bool,
    can_view_diagnostics: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise all local roles and the default without credentials.

    Args:
        role:
            Role to configure or None to exercise the default.
        can_chat:
            Whether the role should be able to submit a question.
        can_view_diagnostics:
            Whether the role should be able to read diagnostics.
        monkeypatch:
            Fixture used to isolate the environment-backed role setting.
    """
    if role is None:
        monkeypatch.delenv("PORTFOLIO_RAG_API_LOCAL_ROLE", raising=False)
    else:
        monkeypatch.setenv("PORTFOLIO_RAG_API_LOCAL_ROLE", role)
    settings = ApiSettings(_env_file=None, authentication_mode="disabled")  # type: ignore[call-arg]
    async with _api_client(settings=settings) as client:
        capabilities = await client.get("/v1/auth/capabilities")
        chat = await client.post("/v1/messages", json={"message": "Hello"})
        diagnostics = await client.get("/diagnostics-probe")

    assert capabilities.status_code == 200
    assert capabilities.json() == {
        "can_chat": can_chat,
        "can_view_diagnostics": can_view_diagnostics,
    }
    assert chat.status_code == (200 if can_chat else 403)
    assert diagnostics.status_code == (204 if can_view_diagnostics else 403)


async def test_capabilities_rejects_invalid_credentials() -> None:
    """Return a safe authentication error for invalid credentials."""
    async with _api_client(
        settings=_authenticated_settings(),
        identity_verifier=_IdentityVerifier(AuthenticationError("synthetic error")),
        identity_resolver=_IdentityResolver(),
    ) as client:
        response = await client.get(
            "/v1/auth/capabilities",
            headers={
                "X-Amzn-Oidc-Data": "invalid-edge-assertion",
                "X-Amzn-Oidc-AccessToken": "invalid-access-token",
            },
        )

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_authentication"


async def test_protected_message_resolves_verified_internal_identity(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify that the verified reviewer reaches identity resolution and logs.

    Args:
        capsys:
            Fixture used to read request logs.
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
    correlated_events = [
        item["event"]
        for item in records
        if item.get("correlation_id") == "authenticated-correlation"
    ]
    assert correlated_events == ["request_completed"]


@pytest.mark.parametrize(
    ("failure", "log_error_code"),
    [
        (AuthenticationError("forged"), "invalid_authentication"),
        (SigningKeyError("signing_key_fetch_failed"), "signing_key_fetch_failed"),
    ],
)
async def test_invalid_credentials_fail_safely(
    failure: Exception,
    log_error_code: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify that the API records safe categories and returns safe responses.

    Args:
        failure:
            Verification failure injected by the fake verifier.
        log_error_code:
            Expected operational category in the correlated warning.
        capsys:
            Fixture used to read structured authentication logs.
    """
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
                "X-Correlation-ID": "auth-failure-correlation",
                "X-Amzn-Oidc-Data": "signed-edge-assertion",
                "X-Amzn-Oidc-AccessToken": "signed-access-token",
            },
        )

    assert response.status_code == 401
    assert verifier.credentials == ("signed-edge-assertion", "signed-access-token")
    assert str(failure) not in response.text
    logs = capsys.readouterr().err
    assert str(failure) not in logs
    records = [json.loads(line) for line in logs.splitlines()]
    (warning,) = [record for record in records if record["level"] == "warning"]
    assert warning["correlation_id"] == "auth-failure-correlation"
    assert warning["error_code"] == log_error_code


async def test_invalid_startup_configuration_omits_input(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Verify that invalid environment values stay out of startup diagnostics.

    Args:
        monkeypatch:
            Fixture used to inject a synthetic invalid setting.
        capsys:
            Fixture used to read the structured startup log.
    """
    monkeypatch.setenv(
        "PORTFOLIO_RAG_API_AUTHENTICATION_MODE", "synthetic-private-input"
    )

    with pytest.raises(ValueError, match="API configuration is invalid") as captured:
        create_app()

    logs = capsys.readouterr().err
    assert captured.value.__suppress_context__
    assert "synthetic-private-input" not in str(captured.value)
    assert "synthetic-private-input" not in logs
    record = json.loads(logs)
    assert record["event"] == "configuration_invalid"
    assert record["service"] == "portfolio-rag-api"


@pytest.mark.parametrize(("database_ready", "status"), [(True, 200), (False, 503)])
async def test_request_summary_omits_successful_health_checks(
    database_ready: bool, status: int, capsys: pytest.CaptureFixture[str]
) -> None:
    """Verify that health responses retain correlation when logging is skipped.

    Args:
        database_ready:
            State returned by the fake database probe.
        status:
            Expected status of the readiness response.
        capsys:
            Fixture used to read request logs.
    """
    async with _api_client(database_ready=database_ready) as client:
        response = await client.get(
            "/health/ready", headers={"X-Correlation-ID": "health-correlation"}
        )

    assert response.status_code == status
    assert response.headers["X-Correlation-ID"] == "health-correlation"
    records = [json.loads(line) for line in capsys.readouterr().err.splitlines()]
    summaries = [record for record in records if record["event"] == "request_completed"]
    assert len(summaries) == (0 if database_ready else 1)


class _FailingIdentityResolver:
    """Simulate a backend identity lookup failure with a private diagnostic."""

    def __init__(self, failure: Exception) -> None:
        """Store the exception to simulate.

        Args:
            failure:
                Exception to raise during identity resolution.
        """
        self._failure = failure

    async def execute(self, principal: AuthenticatedPrincipal) -> Identity:
        """Raise the simulated database error for any principal.

        Args:
            principal:
                Principal passed to the failing resolver and discarded.

        Raises:
            Exception:
                The configured simulated failure.
        """
        del principal
        raise self._failure


@pytest.mark.parametrize(
    ("failure", "error_code"),
    [
        (RuntimeError("synthetic private detail"), "internal_error"),
        (
            IdentityStoreUnavailableError("synthetic private detail"),
            "identity_store_unavailable",
        ),
    ],
)
async def test_identity_failures_return_bounded_correlated_error(
    failure: Exception, error_code: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """Verify safe operational categories for known and unexpected failures.

    Args:
        failure:
            Error raised by the fake resolver.
        error_code:
            Expected category in the request failure log.
        capsys:
            Fixture used to read structured failure logs.
    """
    verifier = _IdentityVerifier()
    async with _api_client(
        settings=_authenticated_settings(),
        identity_verifier=verifier,
        identity_resolver=_FailingIdentityResolver(failure),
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
    logs = capsys.readouterr().err
    assert str(failure) not in logs
    records = [json.loads(line) for line in logs.splitlines()]
    (record,) = [item for item in records if item["event"] == "request_failed"]
    assert record["correlation_id"] == "failure-correlation"
    assert record["error_code"] == error_code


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
