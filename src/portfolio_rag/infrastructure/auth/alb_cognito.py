"""Verification for ALB identity assertions and Cognito access tokens."""

import re
import time
from typing import cast

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric.ec import EllipticCurvePublicKey
from jwt import InvalidTokenError, PyJWK
from jwt.exceptions import InvalidKeyError, PyJWKError

from portfolio_rag.application import (
    AuthenticationError,
    AuthorizationError,
    SigningKeyError,
)
from portfolio_rag.domain import AuthenticatedPrincipal

_ALB_KEY_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,128}")


def _parse_cognito_keys(response: httpx.Response) -> dict[str, PyJWK]:
    """Parse a successful Cognito key response before updating the key cache.

    Args:
        response:
            HTTP response carrying the Cognito key set.

    Returns:
        Parsed keys indexed by their identifiers.

    Raises:
        SigningKeyError:
            The response does not contain a usable key set.
    """
    try:
        document = response.json()
        if not isinstance(document, dict) or not isinstance(document.get("keys"), list):
            raise SigningKeyError("signing_key_response_invalid")

        keys: dict[str, PyJWK] = {}
        for raw_key in document["keys"]:
            if isinstance(raw_key, dict):
                parsed_key = PyJWK.from_dict(raw_key)
                if parsed_key.key_id is not None:
                    keys[parsed_key.key_id] = parsed_key
    except (InvalidKeyError, KeyError, PyJWKError, TypeError, ValueError) as error:
        raise SigningKeyError("signing_key_response_invalid") from error
    if not keys:
        raise SigningKeyError("signing_key_response_invalid")
    return keys


class AlbCognitoIdentityVerifier:
    """Verify the trusted edge and Cognito credentials for one request."""

    def __init__(
        self,
        *,
        region: str,
        load_balancer_arn: str,
        user_pool_id: str,
        client_id: str,
        required_group: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """Configure expected issuers, signers, and authorization group.

        Args:
            region:
                AWS region containing the ALB and Cognito user pool.
            load_balancer_arn:
                Exact trusted signer ARN expected in the ALB JWT header.
            user_pool_id:
                Cognito user pool whose access tokens are accepted.
            client_id:
                Cognito app client used by the ALB authentication action.
            required_group:
                Cognito group required for application authorization.
            transport:
                Optional HTTP transport used by isolated tests.
        """
        self._load_balancer_arn = load_balancer_arn
        self._client_id = client_id
        self._required_group = required_group
        self._issuer = f"https://cognito-idp.{region}.amazonaws.com/{user_pool_id}"
        self._alb_key_base_url = f"https://public-keys.auth.elb.{region}.amazonaws.com"
        self._transport = transport
        self._alb_keys: dict[str, EllipticCurvePublicKey] = {}
        self._cognito_keys: dict[str, PyJWK] = {}

    async def verify(
        self, identity_assertion: str, access_token: str
    ) -> AuthenticatedPrincipal:
        """Verify both credentials, their shared subject, and group membership.

        Args:
            identity_assertion:
                Signed ALB assertion containing the user's identity claims.
            access_token:
                Signed Cognito token containing the subject and group claims.

        Returns:
            Verified external subject and email when the email claim is verified.

        Raises:
            AuthenticationError:
                If either credential fails cryptographic or semantic validation.
            SigningKeyError:
                If trusted key material cannot be fetched or parsed.
            AuthorizationError:
                If the verified access token lacks the required Cognito group.
        """
        try:
            assertion_header = cast(
                dict[str, object], jwt.get_unverified_header(identity_assertion)
            )
            self._validate_assertion_header(assertion_header)
            assertion_key_id = self._key_id(assertion_header)
            if _ALB_KEY_ID_PATTERN.fullmatch(assertion_key_id) is None:
                raise AuthenticationError("The edge signing-key identifier is invalid.")
            assertion_key = await self._get_alb_key(assertion_key_id)
            assertion_claims = cast(
                dict[str, object],
                jwt.decode(
                    identity_assertion,
                    assertion_key,
                    algorithms=["ES256"],
                    options={
                        "require": ["sub"],
                        "verify_aud": False,
                        "verify_exp": False,
                    },
                ),
            )

            access_header = cast(
                dict[str, object], jwt.get_unverified_header(access_token)
            )
            # Cognito uses its key ID only to select a key from the pool's JWKS.
            access_key = await self._get_cognito_key(self._key_id(access_header))
            access_claims = cast(
                dict[str, object],
                jwt.decode(
                    access_token,
                    access_key.key,
                    algorithms=["RS256"],
                    issuer=self._issuer,
                    options={"require": ["exp", "iss", "sub"], "verify_aud": False},
                ),
            )
            self._validate_access_claims(access_claims)
        except httpx.HTTPError as error:
            raise SigningKeyError("signing_key_fetch_failed") from error
        except InvalidKeyError as error:
            raise SigningKeyError("signing_key_response_invalid") from error
        except (InvalidTokenError, KeyError, TypeError, ValueError) as error:
            raise AuthenticationError("Credentials could not be verified.") from error

        assertion_subject = self._required_string(assertion_claims, "sub")
        access_subject = self._required_string(access_claims, "sub")
        if assertion_subject != access_subject:
            raise AuthenticationError("Credential subjects do not match.")
        if len(assertion_subject) > 128:
            raise AuthenticationError("The credential subject is invalid.")

        groups = access_claims.get("cognito:groups", [])
        if not isinstance(groups, list) or self._required_group not in groups:
            raise AuthorizationError("The principal lacks the required group.")

        email_value = assertion_claims.get("email")
        email_verified = assertion_claims.get("email_verified")
        email = (
            email_value
            if isinstance(email_value, str)
            and (email_verified is True or email_verified == "true")
            else None
        )
        if email is not None and len(email) > 320:
            raise AuthenticationError("The credential email is invalid.")
        return AuthenticatedPrincipal(external_subject=assertion_subject, email=email)

    def _validate_assertion_header(self, header: dict[str, object]) -> None:
        """Reject assertions not signed for this exact application edge.

        Args:
            header:
                Decoded ALB assertion header, inspected before signature verification.

        Raises:
            AuthenticationError:
                The algorithm, signer, client, or expiration is invalid.
        """
        if header.get("alg") != "ES256":
            raise AuthenticationError("Unexpected assertion algorithm.")
        if header.get("signer") != self._load_balancer_arn:
            raise AuthenticationError("Unexpected assertion signer.")
        if header.get("client") != self._client_id:
            raise AuthenticationError("Unexpected assertion client.")
        expiration = header.get("exp")
        if isinstance(expiration, bool) or not isinstance(
            expiration, str | int | float
        ):
            raise AuthenticationError("The edge assertion has expired.")
        try:
            expiration_timestamp = float(expiration)
        except ValueError as error:
            raise AuthenticationError("The edge assertion has expired.") from error
        if expiration_timestamp <= time.time():
            raise AuthenticationError("The edge assertion has expired.")

    def _validate_access_claims(self, claims: dict[str, object]) -> None:
        """Reject Cognito tokens issued for another use or client.

        Args:
            claims:
                Claims from the signature-verified Cognito token.

        Raises:
            AuthenticationError:
                The token is not an access token for the configured client.
        """
        if claims.get("token_use") != "access":
            raise AuthenticationError("An access token is required.")
        if claims.get("client_id") != self._client_id:
            raise AuthenticationError("Unexpected access-token client.")

    async def _get_alb_key(self, key_id: str) -> EllipticCurvePublicKey:
        """Return a cached ALB public key from the fixed regional endpoint.

        Args:
            key_id:
                Validated ALB signing key identifier.

        Returns:
            Verification key parsed from the regional ALB key response.

        Raises:
            AuthenticationError:
                The ALB signing key identifier is unknown.
            SigningKeyError:
                The ALB response does not contain a usable key.
            httpx.HTTPError:
                Fetching a key fails or the service returns another error status.
        """
        if key_id not in self._alb_keys:
            async with httpx.AsyncClient(
                transport=self._transport, timeout=3.0
            ) as client:
                response = await client.get(f"{self._alb_key_base_url}/{key_id}")
                if response.status_code == 404:
                    raise AuthenticationError("The ALB signing key is unknown.")
                response.raise_for_status()
            try:
                algorithm = jwt.get_algorithm_by_name("ES256")
                key: object = algorithm.prepare_key(response.text)
            except (InvalidKeyError, TypeError, ValueError) as error:
                raise SigningKeyError("signing_key_response_invalid") from error
            if not isinstance(key, EllipticCurvePublicKey):
                raise SigningKeyError("signing_key_response_invalid")
            self._alb_keys[key_id] = key
        return self._alb_keys[key_id]

    async def _get_cognito_key(self, key_id: str) -> PyJWK:
        """Return a cached Cognito signing key from the pool's JWKS document.

        Args:
            key_id:
                Cognito token key ID used to look up a key from the configured pool.

        Returns:
            Parsed JSON Web Key for the requested identifier.

        Raises:
            AuthenticationError:
                The key ID is absent after refreshing the cache.
            SigningKeyError:
                The key set is malformed or cannot be decoded.
            httpx.HTTPError:
                Fetching the key set fails or returns an error status.
        """
        if key_id not in self._cognito_keys:
            async with httpx.AsyncClient(
                transport=self._transport, timeout=3.0
            ) as client:
                response = await client.get(f"{self._issuer}/.well-known/jwks.json")
                response.raise_for_status()
            self._cognito_keys.update(_parse_cognito_keys(response))
        try:
            return self._cognito_keys[key_id]
        except KeyError as error:
            raise AuthenticationError("The Cognito signing key is unknown.") from error

    @staticmethod
    def _key_id(header: dict[str, object]) -> str:
        """Return a nonempty, bounded signing-key identifier.

        Args:
            header:
                Decoded credential header containing a key identifier.

        Returns:
            The key ID, with a length between 1 and 128 characters.

        Raises:
            AuthenticationError:
                The identifier is missing, invalid, or too long.
        """
        key_id = header.get("kid")
        if not isinstance(key_id, str) or not 1 <= len(key_id) <= 128:
            raise AuthenticationError("The signing-key identifier is invalid.")
        return key_id

    @staticmethod
    def _required_string(claims: dict[str, object], name: str) -> str:
        """Return one required non-empty string claim.

        Args:
            claims:
                Decoded credential claims to inspect.
            name:
                Name of the required claim.

        Returns:
            The original nonempty string claim.

        Raises:
            AuthenticationError:
                The claim is absent, empty, or not a string.
        """
        value = claims.get(name)
        if not isinstance(value, str) or not value:
            raise AuthenticationError(f"The {name} claim is invalid.")
        return value
