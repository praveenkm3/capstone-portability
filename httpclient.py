from __future__ import annotations

import logging
import random
import time
from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar, cast, overload

import requests

logger = logging.getLogger(__name__)

RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})

F = TypeVar("F", bound=Callable[..., Any])


def is_retryable_error(exc: BaseException) -> bool:
    """Classify failures: only transient network errors and retryable
    statuses (429, 502/503/504) deserve another attempt; other client
    errors must fail fast so we don't hammer a request that will never
    succeed."""
    if isinstance(exc, (requests.exceptions.Timeout, requests.exceptions.ConnectionError)):
        return True
    if isinstance(exc, requests.exceptions.HTTPError):
        response = exc.response
        return response is not None and response.status_code in RETRYABLE_STATUS_CODES
    return False


def compute_backoff_delay(attempt: int, base_delay: float, max_delay: float) -> float:
    """Exponential backoff capped at max_delay, with full jitter so
    concurrent callers don't retry in lockstep (thundering herd)."""
    delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
    return random.uniform(0, delay)


@overload
def retry_with_backoff(func: F) -> F: ...


@overload
def retry_with_backoff(
    func: None = None,
    *,
    max_attempts: int = ...,
    base_delay: float = ...,
    max_delay: float = ...,
    sleep: Callable[[float], None] | None = ...,
) -> Callable[[F], F]: ...


def retry_with_backoff(
    func: F | None = None,
    *,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
    sleep: Callable[[float], None] | None = None,
) -> F | Callable[[F], F]:
    """Retry transient failures with exponential backoff + jitter so one
    flaky hop doesn't fail the whole run. Non-transient errors and
    exhausted attempts re-raise the original exception. Usable bare or
    with arguments; `sleep` is injectable for tests."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")

    def decorator(target: F) -> F:
        @wraps(target)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            for attempt in range(1, max_attempts + 1):
                try:
                    return target(*args, **kwargs)
                except Exception as exc:
                    if not is_retryable_error(exc):
                        logger.error(
                            "%s failed with non-retryable error on attempt %d/%d: %s: %s",
                            target.__name__,
                            attempt,
                            max_attempts,
                            type(exc).__name__,
                            exc,
                        )
                        raise
                    if attempt == max_attempts:
                        logger.error(
                            "%s failed after %d attempts: %s: %s",
                            target.__name__,
                            max_attempts,
                            type(exc).__name__,
                            exc,
                        )
                        raise
                    delay = compute_backoff_delay(attempt, base_delay, max_delay)
                    logger.warning(
                        "%s failed transiently on attempt %d/%d (%s: %s); retrying in %.2fs",
                        target.__name__,
                        attempt,
                        max_attempts,
                        type(exc).__name__,
                        exc,
                        delay,
                    )
                    (sleep if sleep is not None else time.sleep)(delay)
            raise AssertionError("retry loop exited unexpectedly")  # pragma: no cover

        return cast(F, wrapper)

    if func is None:
        return decorator
    return decorator(func)


@retry_with_backoff(max_attempts=3)
def fetch_json(url: str) -> dict:
    response = requests.get(url, timeout=5)
    response.raise_for_status()
    return response.json()
