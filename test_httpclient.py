import time

import pytest
import requests

from httpclient import fetch_json, retry_with_backoff


def test_fetch_json_success(requests_mock):
    requests_mock.get("https://example.com/data", json={"ok": True})
    result = fetch_json("https://example.com/data")
    assert result == {"ok": True}


def test_fetch_json_raises_on_error(requests_mock):
    requests_mock.get("https://example.com/data", status_code=500)
    with pytest.raises(requests.exceptions.HTTPError):
        fetch_json("https://example.com/data")


def test_retry_first_try_success(requests_mock, monkeypatch):
    sleeps = []
    monkeypatch.setattr(time, "sleep", sleeps.append)
    requests_mock.get("https://example.com/data", json={"ok": True})
    result = fetch_json("https://example.com/data")
    assert result == {"ok": True}
    assert requests_mock.call_count == 1
    assert sleeps == []


def test_retry_then_success(requests_mock, monkeypatch):
    sleeps = []
    monkeypatch.setattr(time, "sleep", sleeps.append)
    requests_mock.get(
        "https://example.com/data",
        [
            {"status_code": 503},
            {"status_code": 503},
            {"json": {"ok": True}},
        ],
    )
    result = fetch_json("https://example.com/data")
    assert result == {"ok": True}
    assert requests_mock.call_count == 3
    assert len(sleeps) == 2
    # backoff grows exponentially (0.5s then 1.0s cap) with jitter inside
    assert 0.0 <= sleeps[0] <= 0.5
    assert 0.0 <= sleeps[1] <= 1.0


def test_retry_exhaustion_raises(requests_mock, monkeypatch):
    sleeps = []
    monkeypatch.setattr(time, "sleep", sleeps.append)
    requests_mock.get("https://example.com/data", status_code=503)
    with pytest.raises(requests.exceptions.HTTPError):
        fetch_json("https://example.com/data")
    assert requests_mock.call_count == 3  # default max_attempts
    assert len(sleeps) == 2  # slept between attempts, not after the last


def test_retry_fails_fast_on_non_retryable(requests_mock, monkeypatch):
    sleeps = []
    monkeypatch.setattr(time, "sleep", sleeps.append)
    requests_mock.get("https://example.com/data", status_code=404)
    with pytest.raises(requests.exceptions.HTTPError):
        fetch_json("https://example.com/data")
    assert requests_mock.call_count == 1
    assert sleeps == []


def test_retry_max_attempts_configurable():
    calls = []

    @retry_with_backoff(max_attempts=5, sleep=lambda _d: None)
    def always_transient():
        calls.append(1)
        raise requests.exceptions.ConnectTimeout("boom")

    with pytest.raises(requests.exceptions.ConnectTimeout):
        always_transient()
    assert len(calls) == 5
