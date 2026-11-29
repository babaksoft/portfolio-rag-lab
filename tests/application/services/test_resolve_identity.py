"""Test how the identity service forwards an authenticated principal."""

import asyncio
from uuid import UUID

from portfolio_rag.application.services import ResolveIdentityService
from portfolio_rag.domain import AuthenticatedPrincipal, Identity


class _IdentityRepository:
    """Simulate identity persistence with a fixed internal ID.

    Attributes:
        principal:
            The latest principal received, or None before resolution.
    """

    def __init__(self) -> None:
        """Initialize principal capture before the first repository call."""
        self.principal: AuthenticatedPrincipal | None = None

    async def resolve(self, principal: AuthenticatedPrincipal) -> Identity:
        """Capture the supplied principal and return its simulated stored identity.

        Args:
            principal:
                Principal to remember for the service delegation assertion.

        Returns:
            Identity with the fixture's stable UUID and the supplied subject and email.
        """
        self.principal = principal
        return Identity(
            id=UUID("11111111-1111-1111-1111-111111111111"),
            external_subject=principal.external_subject,
            email=principal.email,
        )


def test_resolves_verified_principal_through_repository() -> None:
    """Verify that the service delegates identity resolution to its repository."""
    repository = _IdentityRepository()
    service = ResolveIdentityService(repository)
    principal = AuthenticatedPrincipal(
        external_subject="stable-subject",
        email="reviewer@example.com",
    )

    identity = asyncio.run(service.execute(principal))

    assert repository.principal == principal
    assert identity.external_subject == "stable-subject"
