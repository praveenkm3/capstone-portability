import pytest
import requests

from httpclient import fetch_json


def test_fetch_json_success(requests_mock):
    requests_mock.get("https://example.com/data", json={"ok": True})
    result = fetch_json("https://example.com/data")
    assert result == {"ok": True}


def test_fetch_json_retries_then_succeeds(requests_mock, monkeypatch):
    requests_mock.get(
        "https://example.com/data",
        [
            {"status_code": 503},
            {"json": {"ok": True}},
        ],
    )
    monkeypatch.setattr("httpclient.time.sleep", lambda _: None)

    result = fetch_json("https://example.com/data")

    assert result == {"ok": True}
    assert requests_mock.call_count == 2


def test_fetch_json_raises_after_retry_exhaustion(requests_mock, monkeypatch):
    requests_mock.get("https://example.com/data", status_code=504)
    monkeypatch.setattr("httpclient.time.sleep", lambda _: None)

    with pytest.raises(requests.exceptions.HTTPError):
        fetch_json("https://example.com/data")

    assert requests_mock.call_count == 3


def test_fetch_json_does_not_retry_non_retryable_error(requests_mock):
    requests_mock.get("https://example.com/data", status_code=400)

    with pytest.raises(requests.exceptions.HTTPError):
        fetch_json("https://example.com/data")

    assert requests_mock.call_count == 1
