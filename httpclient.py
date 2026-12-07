import logging
import random
import time
from collections.abc import Callable
from functools import wraps
from typing import TypeVar

import requests

T = TypeVar("T")

logger = logging.getLogger(__name__)
RETRYABLE_STATUS_CODES = {429, 502, 503, 504}


def retry_with_backoff(
    *, max_attempts: int = 3, base_delay: float = 0.5, max_delay: float = 8.0
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Retry transient request failures to tolerate temporary API outages."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if base_delay < 0 or max_delay < 0:
        raise ValueError("backoff delays must not be negative")

    def decorate(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapped(*args: object, **kwargs: object) -> T:
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except requests.RequestException as error:
                    response = error.response if isinstance(error, requests.HTTPError) else None
                    retryable = isinstance(error, requests.Timeout) or (
                        response is not None
                        and response.status_code in RETRYABLE_STATUS_CODES
                    )
                    if not retryable:
                        logger.error("Request failed without retry: %s", error)
                        raise
                    if attempt == max_attempts:
                        logger.error(
                            "Request failed after %d attempts: %s", max_attempts, error
                        )
                        raise

                    delay_cap = min(max_delay, base_delay * 2 ** (attempt - 1))
                    delay = random.uniform(0, delay_cap)
                    logger.warning(
                        "Transient request failure on attempt %d/%d; retrying in %.2f seconds: %s",
                        attempt,
                        max_attempts,
                        delay,
                        error,
                    )
                    time.sleep(delay)
            raise RuntimeError("retry loop exited unexpectedly")

        return wrapped

    return decorate


@retry_with_backoff(max_attempts=3)
def fetch_json(url: str) -> dict:
    response = requests.get(url, timeout=5)
    response.raise_for_status()
    return response.json()
