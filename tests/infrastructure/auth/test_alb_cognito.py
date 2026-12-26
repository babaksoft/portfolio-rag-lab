"""Test ALB and Cognito credential verification with local keys."""

import asyncio
import json
import time
from functools import partial

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from jwt.algorithms import RSAAlgorithm

from portfolio_rag.application import (
    AuthenticationError,
    SigningKeyError,
)
from portfolio_rag.infrastructure.auth import AlbCognitoIdentityVerifier

REGION = "us-east-1"
POOL_ID = "us-east-1_example"
CLIENT_ID = "client-id"
COGNITO_KEY_ID = "example+pool/signing-key="
ALB_ARN = (
    "arn:aws:elasticloadbalancing:us-east-1:123456789012:"
    "loadbalancer/app/portfolio/1234"
)


def _signing_key_response(
    request: httpx.Request, *, responses: dict[str, httpx.Response]
) -> httpx.Response:
    """Serve the prepared signing key response by path or return a 404.

    Args:
        request:
            Mock request whose URL path selects the response.
        responses:
            Prepared key endpoint responses indexed by URL path.

    Returns:
        The configured response or HTTP 404 for an unknown path.
    """
    if request.url.path in responses:
        return responses[request.url.path]
    return httpx.Response(404)


def _fail_signing_key_request(request: httpx.Request) -> httpx.Response:
    """Simulate a connection failure when fetching signing keys.

    Args:
        request:
            Mock request to attach to the simulated network error.

    Raises:
        httpx.ConnectError:
            Always raised to simulate an unavailable key endpoint.
    """
    raise httpx.ConnectError("Signing keys unavailable.", request=request)


def _credentials(
    groups: object,
    *,
    email_verified: bool | str = True,
    alb_response: httpx.Response | None = None,
    cognito_response: httpx.Response | None = None,
) -> tuple[str, str, httpx.MockTransport]:
    """Build signed credentials for one subject and serve their public keys.

    Args:
        groups:
            Cognito group claim, or None to omit it from the access token.
        email_verified:
            Value to include as the assertion's email verification claim.
        alb_response:
            Optional override for the ALB signing key response.
        cognito_response:
            Optional override for the Cognito signing key response.

    Returns:
        The ALB assertion, Cognito access token, and mock signing key transport.
    """
    now = int(time.time())
    subject = "11111111-2222-3333-4444-555555555555"
    alb_private_key = ec.generate_private_key(ec.SECP256R1())
    alb_public_key = alb_private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    cognito_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    cognito_jwk = json.loads(RSAAlgorithm.to_jwk(cognito_private_key.public_key()))
    cognito_jwk["kid"] = COGNITO_KEY_ID

    assertion = jwt.encode(
        {
            "sub": subject,
            "email": "reviewer@example.com",
            "email_verified": email_verified,
        },
        alb_private_key,
        algorithm="ES256",
        headers={
            "kid": "alb-key",
            "signer": ALB_ARN,
            "client": CLIENT_ID,
            "exp": now + 300,
        },
    )
    access_token = jwt.encode(
        {
            "sub": subject,
            "iss": f"https://cognito-idp.{REGION}.amazonaws.com/{POOL_ID}",
            "client_id": CLIENT_ID,
            "token_use": "access",
            **({"cognito:groups": groups} if groups is not None else {}),
            "exp": now + 300,
        },
        cognito_private_key,
        algorithm="RS256",
        headers={"kid": COGNITO_KEY_ID},
    )

    responses = {
        "/alb-key": alb_response or httpx.Response(200, content=alb_public_key),
        f"/{POOL_ID}/.well-known/jwks.json": cognito_response
        or httpx.Response(200, json={"keys": [cognito_jwk]}),
    }
    transport = httpx.MockTransport(partial(_signing_key_response, responses=responses))
    return assertion, access_token, transport


def _verifier(transport: httpx.MockTransport) -> AlbCognitoIdentityVerifier:
    """Build a verifier that fetches keys through the mock transport.

    Args:
        transport:
            Mock transport supplying key lookup responses.

    Returns:
        Verifier configured with the synthetic ALB, user pool, and app client.
    """
    return AlbCognitoIdentityVerifier(
        region=REGION,
        load_balancer_arn=ALB_ARN,
        user_pool_id=POOL_ID,
        client_id=CLIENT_ID,
        transport=transport,
    )


@pytest.mark.parametrize(
    ("groups", "expected_groups"),
    [
        (["reviewers"], {"reviewers"}),
        (["operators"], {"operators"}),
        (
            ["reviewers", "operators", "other-group"],
            {"reviewers", "operators", "other-group"},
        ),
        (None, set()),
    ],
)
def test_verifies_matching_credentials_and_carries_groups(
    groups: list[str] | None, expected_groups: set[str]
) -> None:
    """Return all memberships from a valid access token.

    Args:
        groups:
            Signed groups claim or None to omit the claim.
        expected_groups:
            Memberships expected on the resulting principal.
    """
    assertion, access_token, transport = _credentials(groups)

    principal = asyncio.run(_verifier(transport).verify(assertion, access_token))

    assert principal.external_subject == "11111111-2222-3333-4444-555555555555"
    assert principal.email == "reviewer@example.com"
    assert principal.groups == expected_groups


@pytest.mark.parametrize("groups", ["operators", ["reviewers", 123], [""]])
def test_rejects_malformed_group_claim(groups: object) -> None:
    """Reject malformed signed group claims.

    Args:
        groups:
            Malformed value in the signed access token.
    """
    assertion, access_token, transport = _credentials(groups)

    with pytest.raises(AuthenticationError, match="group claim is invalid"):
        asyncio.run(_verifier(transport).verify(assertion, access_token))


def test_rejects_credentials_when_signing_keys_are_unavailable() -> None:
    """Verify that missing signing keys prevent credential verification."""
    assertion, access_token, _transport = _credentials(["reviewers"])
    verifier = _verifier(httpx.MockTransport(_fail_signing_key_request))

    with pytest.raises(SigningKeyError) as captured:
        asyncio.run(verifier.verify(assertion, access_token))

    assert captured.value.error_code == "signing_key_fetch_failed"


@pytest.mark.parametrize(
    ("alb_response", "cognito_response"),
    [
        (httpx.Response(200, text="malformed PEM"), None),
        (None, httpx.Response(200, json={"keys": [{"kid": "bad"}]})),
    ],
)
def test_rejects_malformed_signing_key_response(
    alb_response: httpx.Response | None, cognito_response: httpx.Response | None
) -> None:
    """Verify that unusable key material is classified before token validation.

    Args:
        alb_response:
            Optional malformed ALB key response.
        cognito_response:
            Optional malformed Cognito key response.
    """
    assertion, access_token, transport = _credentials(
        ["reviewers"], alb_response=alb_response, cognito_response=cognito_response
    )

    with pytest.raises(SigningKeyError) as captured:
        asyncio.run(_verifier(transport).verify(assertion, access_token))

    assert captured.value.error_code == "signing_key_response_invalid"


@pytest.mark.parametrize("email_verified", [False, "false"])
def test_ignores_unverified_email(email_verified: bool | str) -> None:
    """Verify that both boolean and string false claims leave the email unset.

    Args:
        email_verified:
            Boolean false or the string "false" in the signed claim.
    """
    assertion, access_token, transport = _credentials(
        ["reviewers"], email_verified=email_verified
    )

    principal = asyncio.run(_verifier(transport).verify(assertion, access_token))

    assert principal.email is None


def test_rejects_client_controlled_identity_assertion() -> None:
    """Verify that a valid access token cannot authenticate a forged assertion."""
    _assertion, access_token, transport = _credentials(["reviewers"])

    with pytest.raises(AuthenticationError):
        asyncio.run(_verifier(transport).verify("forged", access_token))
