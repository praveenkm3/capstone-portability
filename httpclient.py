from __future__ import annotations

import logging
import random
import time
from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar, cast

import requests

logger = logging.getLogger(__name__)

# Status codes that usually mean "try again shortly": rate limiting (429) and
# upstream/gateway hiccups (502/503/504). Every other 4xx/5xx is treated as a
# real failure that retrying will not fix.
RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})

F = TypeVar("F", bound=Callable[..., Any])


def is_retryable(exc: BaseException) -> bool:
    """Return True if `exc` looks transient and is worth retrying.

    Retrying a client error such as 400/401/404 only delays the inevitable
    and can hammer an API that already told us "no", so only timeouts and the
    status codes in RETRYABLE_STATUS_CODES qualify.
    """
    if isinstance(exc, requests.exceptions.Timeout):
        return True
    if isinstance(exc, requests.exceptions.HTTPError) and exc.response is not None:
        return exc.response.status_code in RETRYABLE_STATUS_CODES
    return False


def compute_backoff_delay(attempt: int, base_delay: float) -> float:
    """Return how long to wait after failed attempt number `attempt` (1-based).

    The ceiling doubles each attempt (exponential backoff) so a struggling
    server gets progressively more breathing room. Half of the ceiling is
    randomised (jitter) so many clients failing at the same moment do not all
    retry in lockstep and cause a thundering herd.
    """
    ceiling = base_delay * (2 ** (attempt - 1))
    return ceiling / 2 + random.uniform(0, ceiling / 2)


def _describe_failure(exc: BaseException) -> str:
    if isinstance(exc, requests.exceptions.HTTPError) and exc.response is not None:
        return f"HTTP {exc.response.status_code}"
    return type(exc).__name__


def retry_with_backoff(
    max_attempts: int = 3,
    base_delay: float = 0.5,
    sleep: Callable[[float], None] | None = None,
) -> Callable[[F], F]:
    """Retry the decorated call on transient failures, with backoff and jitter.

    External APIs fail intermittently (timeouts, rate limits, gateway errors);
    without this, a single blip crashes the CLI. Non-transient errors are
    re-raised immediately, and after `max_attempts` total attempts the last
    error is re-raised. Every retry and final failure is logged.

    `sleep` defaults to time.sleep (looked up at call time) and can be
    overridden to make the wrapper testable without real waiting.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            attempt = 1
            while True:
                try:
                    return func(*args, **kwargs)
                except Exception as exc:
                    reason = _describe_failure(exc)
                    if not is_retryable(exc):
                        logger.error(
                            "%s failed with non-retryable error (%s); not retrying",
                            func.__name__,
                            reason,
                        )
                        raise
                    if attempt >= max_attempts:
                        logger.error(
                            "%s failed after %d attempts (%s); giving up",
                            func.__name__,
                            attempt,
                            reason,
                        )
                        raise
                    delay = compute_backoff_delay(attempt, base_delay)
                    logger.warning(
                        "%s attempt %d/%d failed (%s); retrying in %.2fs",
                        func.__name__,
                        attempt,
                        max_attempts,
                        reason,
                        delay,
                    )
                    (sleep or time.sleep)(delay)
                    attempt += 1

        return cast(F, wrapper)

    return decorator


@retry_with_backoff()
def fetch_json(url: str) -> dict:
    """Fetch `url` and return its JSON body.

    Transient failures (timeouts, 429, 502/503/504) are retried up to 3 times
    in total with jittered exponential backoff; other HTTP errors raise
    immediately.
    """
    response = requests.get(url, timeout=5)
    response.raise_for_status()
    return response.json()
