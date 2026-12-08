"""HTTP fetch helper that retries short-lived network failures."""

import logging
import random
import time
from collections.abc import Callable
from typing import TypeVar

import requests

logger = logging.getLogger(__name__)

# These responses often clear up on their own. Other 4xx codes do not.
RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})

T = TypeVar("T")


def _is_retryable(exc: requests.RequestException) -> bool:
    """Return True when trying the same call again may succeed."""
    if isinstance(exc, (requests.Timeout, requests.ConnectionError)):
        return True
    response = getattr(exc, "response", None)
    return response is not None and response.status_code in RETRYABLE_STATUS_CODES


def _delay_seconds(failures_so_far: int, base_delay: float) -> float:
    """Grow the wait after each failure, then pick a random point inside it.

    Jitter keeps many callers from retrying at the same instant.
    """
    ceiling = base_delay * (2 ** (failures_so_far - 1))
    return random.uniform(0, ceiling)


def retry_with_backoff(
    func: Callable[[], T],
    max_attempts: int = 3,
    base_delay: float = 0.1,
) -> T:
    """Run func again after a temporary failure, up to max_attempts.

    The cap is configurable so callers can choose how long to keep trying.
    Errors that will not change on another try, such as a 404, are raised
    on the first attempt.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    for attempt in range(1, max_attempts + 1):
        try:
            return func()
        except requests.RequestException as exc:
            if not _is_retryable(exc) or attempt >= max_attempts:
                logger.error(
                    "request failed on attempt %s of %s: %s",
                    attempt,
                    max_attempts,
                    exc,
                )
                raise
            delay = _delay_seconds(attempt, base_delay)
            logger.warning(
                "temporary error on attempt %s of %s (%s); retrying in %.3f seconds",
                attempt,
                max_attempts,
                exc,
                delay,
            )
            time.sleep(delay)

    raise RuntimeError("retry loop ended without a result")


def fetch_json(url: str, max_attempts: int = 3) -> dict:
    """GET url and return the JSON object in the body.

    Timeouts and a few temporary HTTP statuses are retried with backoff so
    one brief outage does not fail the caller.
    """

    def _once() -> dict:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        body: dict = response.json()
        return body

    return retry_with_backoff(_once, max_attempts=max_attempts)
