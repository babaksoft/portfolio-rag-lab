"""Application boundary for judging saved answers against their evidence."""

from collections.abc import Awaitable, Callable

FaithfulnessJudge = Callable[[str, str, list[str]], Awaitable[float]]


class FaithfulnessJudgeError(Exception):
    """The judge could not evaluate an eligible case."""
