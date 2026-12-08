import logging

import pytest
import requests

from httpclient import fetch_json


def test_fetch_json_success(requests_mock):
    requests_mock.get("https://example.com/data", json={"ok": True})
    result = fetch_json("https://example.com/data")
    assert result == {"ok": True}


def test_fetch_json_raises_on_error(requests_mock):
    requests_mock.get("https://example.com/data", status_code=500)
    with pytest.raises(requests.HTTPError):
        fetch_json("https://example.com/data")
    assert requests_mock.call_count == 1


def test_first_try_success(requests_mock, monkeypatch):
    monkeypatch.setattr(
        "httpclient.time.sleep",
        lambda _delay: pytest.fail("sleep should not run on a first-try success"),
    )
    requests_mock.get("https://example.com/data", json={"ok": True})

    result = fetch_json("https://example.com/data")

    assert result == {"ok": True}
    assert requests_mock.call_count == 1


def test_retry_then_success(requests_mock, monkeypatch, caplog):
    monkeypatch.setattr("httpclient.time.sleep", lambda _delay: None)
    requests_mock.get(
        "https://example.com/data",
        [
            {"status_code": 503},
            {"status_code": 200, "json": {"ok": True}},
        ],
    )

    with caplog.at_level(logging.WARNING):
        result = fetch_json("https://example.com/data", max_attempts=3)

    assert result == {"ok": True}
    assert requests_mock.call_count == 2
    assert "retrying" in caplog.text


def test_retries_exhausted(requests_mock, monkeypatch, caplog):
    monkeypatch.setattr("httpclient.time.sleep", lambda _delay: None)
    requests_mock.get("https://example.com/data", status_code=502)

    with caplog.at_level(logging.ERROR), pytest.raises(requests.HTTPError):
        fetch_json("https://example.com/data", max_attempts=3)

    assert requests_mock.call_count == 3
    assert "request failed" in caplog.text


def test_non_retryable_fails_fast(requests_mock, monkeypatch):
    monkeypatch.setattr(
        "httpclient.time.sleep",
        lambda _delay: pytest.fail("sleep should not run for a client error"),
    )
    requests_mock.get("https://example.com/data", status_code=400)

    with pytest.raises(requests.HTTPError):
        fetch_json("https://example.com/data", max_attempts=3)

    assert requests_mock.call_count == 1


def test_timeout_is_retried_then_succeeds(requests_mock, monkeypatch):
    slept = []
    monkeypatch.setattr("httpclient.time.sleep", slept.append)
    monkeypatch.setattr("httpclient.random.uniform", lambda _low, _high: 0.01)
    requests_mock.get(
        "https://example.com/data",
        [
            {"exc": requests.Timeout},
            {"status_code": 200, "json": {"ok": True}},
        ],
    )

    result = fetch_json("https://example.com/data", max_attempts=3)

    assert result == {"ok": True}
    assert requests_mock.call_count == 2
    assert slept == [0.01]
