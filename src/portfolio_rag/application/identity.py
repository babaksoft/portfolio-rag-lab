"""Application ports and failures for verified identity resolution."""

from typing import Literal, Protocol

from portfolio_rag.domain import AuthenticatedPrincipal, Identity


class AuthenticationError(Exception):
    """Credentials are absent, invalid, expired, or internally inconsistent."""


class SigningKeyError(AuthenticationError):
    """The verifier could not obtain usable signing key material.

    Attributes:
        error_code:
            Safe category for the signing key lookup failure.
    """

    error_code: Literal["signing_key_fetch_failed", "signing_key_response_invalid"]

    def __init__(
        self,
        error_code: Literal["signing_key_fetch_failed", "signing_key_response_invalid"],
    ) -> None:
        """Create a failure with a bounded diagnostic category.

        Args:
            error_code:
                Category describing the fetch or response failure.
        """
        super().__init__("Signing key verification is unavailable.")
        self.error_code = error_code


class AuthorizationError(Exception):
    """A verified principal lacks required application access."""


class IdentityVerifier(Protocol):
    """Verify boundary credentials and enforce the configured access group."""

    async def verify(
        self, identity_assertion: str, access_token: str
    ) -> AuthenticatedPrincipal:
        """Return a principal only after both credentials are verified.

        Args:
            identity_assertion:
                Signed assertion supplied by the application edge.
            access_token:
                Signed access token supplied with the assertion.

        Returns:
            Verified external subject and email when the email is verified.

        Raises:
            AuthenticationError:
                Credentials cannot be verified.
            SigningKeyError:
                Signing key material could not be fetched or parsed.
            AuthorizationError:
                The verified principal lacks application access.
        """
        ...


class IdentityResolver(Protocol):
    """Resolve a verified principal to a stable internal identity."""

    async def execute(self, principal: AuthenticatedPrincipal) -> Identity:
        """Return the stable identity for the verified principal.

        Args:
            principal:
                Verified external subject and optional email.

        Returns:
            The persistent identity associated with that subject.

        Raises:
            IdentityStoreUnavailableError:
                The backing store could not complete the lookup.
        """
        ...
