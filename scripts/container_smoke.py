#!/usr/bin/env python3
"""Build, start, verify, and stop the local Docker Compose runtime."""

import argparse
import subprocess
import time
from collections.abc import Sequence

from portfolio_rag import configure_structured_logging

COMPOSE_COMMAND = ("docker", "compose")
SHUTDOWN_GRACE_SECONDS = 10
SHUTDOWN_BOUND_SECONDS = 15


def _arg_parser() -> argparse.ArgumentParser:
    """Define the help and usage for the container smoke test.

    Returns:
        Parser for the smoke test command, which takes no inputs.
    """
    return argparse.ArgumentParser(description=__doc__)


def _run_compose(arguments: Sequence[str]) -> None:
    """Run a Docker Compose command and require it to succeed.

    Args:
        arguments:
            Arguments appended to the Docker Compose command.

    Raises:
        OSError:
            Docker cannot be started.
        subprocess.CalledProcessError:
            Docker Compose exits unsuccessfully.
    """
    subprocess.run([*COMPOSE_COMMAND, *arguments], check=True)


def _capture_compose(arguments: Sequence[str]) -> str:
    """Run a Docker Compose command and return its standard output.

    Args:
        arguments:
            Arguments appended to the Docker Compose command.

    Returns:
        Captured standard output with surrounding whitespace removed.

    Raises:
        OSError:
            Docker cannot be started.
        subprocess.CalledProcessError:
            Docker Compose exits unsuccessfully.
    """
    result = subprocess.run(
        [*COMPOSE_COMMAND, *arguments],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _verify_runtime() -> None:
    """Verify runtime identities, image contents, and UI-to-API communication.

    Raises:
        RuntimeError:
            A service runs under an unexpected user ID.
        OSError:
            Docker cannot be started.
        subprocess.CalledProcessError:
            Docker Compose or an in-container check fails.
    """
    for service in ("api", "ui"):
        user_id = _capture_compose(("exec", "-T", service, "id", "-u"))
        if user_id != "10001":
            message = f"{service} runs as UID {user_id}, expected 10001."
            raise RuntimeError(message)

        _run_compose(("exec", "-T", service, "test", "!", "-e", "/app/.env"))
        _run_compose(("exec", "-T", service, "test", "!", "-x", "/usr/local/bin/uv"))

    client_smoke = (
        "from portfolio_rag.ui import ApiClientError, PortfolioApiClient, UiSettings\n"
        "try:\n"
        "    PortfolioApiClient(UiSettings()).answer_message('   ')\n"
        "except ApiClientError as error:\n"
        "    assert error.code == 'invalid_request'\n"
        "else:\n"
        "    raise AssertionError('Expected the API to reject a blank message')"
    )
    _run_compose(("exec", "-T", "ui", "python", "-c", client_smoke))


def _stop_runtime() -> float:
    """Stop the composed runtime and return elapsed seconds.

    Returns:
        Seconds required for Compose to stop and remove the runtime.

    Raises:
        OSError:
            Docker cannot be started.
        subprocess.CalledProcessError:
            Docker Compose cannot stop the runtime.
    """
    started_at = time.monotonic()
    _run_compose(("down", "--timeout", str(SHUTDOWN_GRACE_SECONDS)))
    return time.monotonic() - started_at


def _smoke_test() -> None:
    """Exercise the local runtime and report its shutdown duration.

    Raises:
        RuntimeError:
            A runtime check fails or shutdown exceeds the expected duration.
        OSError:
            Docker cannot be started.
        subprocess.CalledProcessError:
            Docker Compose or an in-container check fails.
    """
    try:
        _run_compose(("up", "--build", "--wait", "--wait-timeout", "120"))
        _verify_runtime()
    finally:
        shutdown_seconds = _stop_runtime()

    if shutdown_seconds > SHUTDOWN_BOUND_SECONDS:
        message = (
            f"Container shutdown took {shutdown_seconds:.1f} seconds "
            f"and exceeded the {SHUTDOWN_BOUND_SECONDS}-second limit."
        )
        raise RuntimeError(message)

    print(
        "Container smoke test passed; shutdown completed in "
        f"{shutdown_seconds:.1f} seconds."
    )


def main() -> None:
    """Run the local container smoke test and report failures.

    Raises:
        SystemExit:
            Help was requested, argument parsing failed, or the smoke test failed.
    """
    parser = _arg_parser()
    parser.parse_args()
    configure_structured_logging(service="portfolio-rag-container-smoke")

    try:
        _smoke_test()
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        parser.exit(1, f"{parser.prog}: error: Container smoke test failed: {exc}\n")


if __name__ == "__main__":
    main()
