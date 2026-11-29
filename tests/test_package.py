"""Smoke-test the installed package import."""

import portfolio_rag


def test_package_is_importable() -> None:
    """Verify that the package imports under its expected name."""
    assert portfolio_rag.__name__ == "portfolio_rag"
