"""Application ports and failures for verified identity resolution."""

from typing import Protocol

from portfolio_rag.domain import AuthenticatedPrincipal, Identity


class AuthenticationError(Exception):
    """Credentials are absent, invalid, expired, or internally inconsistent."""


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
        """
        ...
