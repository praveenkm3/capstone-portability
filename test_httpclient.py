import logging

import pytest
import requests

import httpclient
from httpclient import compute_backoff_delay, fetch_json, retry_with_backoff


def test_fetch_json_success(requests_mock):
    requests_mock.get("https://example.com/data", json={"ok": True})
    result = fetch_json("https://example.com/data")
    assert result == {"ok": True}


def test_fetch_json_raises_on_error(requests_mock):
    requests_mock.get("https://example.com/data", status_code=500)
    try:
        fetch_json("https://example.com/data")
        assert False, "expected an exception"
    except Exception:
        pass


# --- Retry behaviour -------------------------------------------------------
URL = "https://example.com/data"


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Record backoff delays instead of actually sleeping."""
    recorded: list[float] = []
    monkeypatch.setattr(httpclient.time, "sleep", recorded.append)
    return recorded


def test_success_on_first_try_does_not_retry(requests_mock, sleeps):
    requests_mock.get(URL, json={"ok": True})

    assert fetch_json(URL) == {"ok": True}
    assert requests_mock.call_count == 1
    assert sleeps == []


def test_success_after_transient_failures(requests_mock, sleeps, caplog):
    requests_mock.get(
        URL,
        [
            {"status_code": 503},
            {"status_code": 429},
            {"json": {"ok": True}},
        ],
    )

    with caplog.at_level(logging.WARNING, logger="httpclient"):
        assert fetch_json(URL) == {"ok": True}

    assert requests_mock.call_count == 3
    assert len(sleeps) == 2
    messages = [r.getMessage() for r in caplog.records]
    assert any("attempt 1/3" in m and "HTTP 503" in m for m in messages)
    assert any("attempt 2/3" in m and "HTTP 429" in m for m in messages)


def test_timeout_is_retried(requests_mock, sleeps):
    requests_mock.get(
        URL,
        [
            {"exc": requests.exceptions.ConnectTimeout},
            {"json": {"ok": True}},
        ],
    )

    assert fetch_json(URL) == {"ok": True}
    assert requests_mock.call_count == 2
    assert len(sleeps) == 1


def test_raises_after_max_attempts_exhausted(requests_mock, sleeps, caplog):
    requests_mock.get(URL, status_code=503)

    error = requests.exceptions.HTTPError
    with caplog.at_level(logging.ERROR, logger="httpclient"), pytest.raises(error):
        fetch_json(URL)

    assert requests_mock.call_count == 3
    assert len(sleeps) == 2
    assert any("giving up" in r.getMessage() for r in caplog.records)


@pytest.mark.parametrize("status_code", [400, 401, 404, 500])
def test_non_retryable_error_fails_fast(requests_mock, sleeps, status_code):
    requests_mock.get(URL, status_code=status_code)

    with pytest.raises(requests.exceptions.HTTPError):
        fetch_json(URL)

    assert requests_mock.call_count == 1
    assert sleeps == []


def test_max_attempts_is_configurable() -> None:
    calls: list[int] = []
    delays: list[float] = []

    @retry_with_backoff(max_attempts=5, base_delay=0.1, sleep=delays.append)
    def always_times_out() -> None:
        calls.append(1)
        raise requests.exceptions.ReadTimeout()

    with pytest.raises(requests.exceptions.ReadTimeout):
        always_times_out()

    assert len(calls) == 5
    assert len(delays) == 4


def test_backoff_grows_exponentially_with_bounded_jitter():
    for attempt in range(1, 6):
        ceiling = 0.5 * 2 ** (attempt - 1)
        for _ in range(50):
            delay = compute_backoff_delay(attempt, 0.5)
            assert ceiling / 2 <= delay <= ceiling


def test_invalid_max_attempts_rejected():
    with pytest.raises(ValueError):
        retry_with_backoff(max_attempts=0)
