"""Unit tests for acquire.py. None of these call the real API."""

import json

import pytest
import requests

import acquire
from acquire import AcquireError, chunk, fetch_foods, get_api_key, load_foods


class FakeResponse:
    """Stands in for a requests.Response so tests do not need the internet."""

    def __init__(self, data, status=200):
        self.data = data
        self.status_code = status

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(response=self)


def test_chunk_splits_into_batches():
    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]


def test_get_api_key_missing(monkeypatch):
    monkeypatch.setattr(acquire, "load_dotenv", lambda: None)  # don't read the real .env
    monkeypatch.delenv("USDA_API_KEY", raising=False)
    with pytest.raises(AcquireError, match="USDA_API_KEY"):
        get_api_key()


def test_fetch_foods_batches_requests_of_20(monkeypatch):
    calls = []

    def fake_get(url, params, headers, timeout):
        ids = [int(i) for i in params["fdcIds"].split(",")]
        calls.append(ids)
        return FakeResponse([{"fdcId": i} for i in ids])

    monkeypatch.setattr(requests, "get", fake_get)
    foods = fetch_foods(list(range(1, 46)), api_key="test")
    assert [len(c) for c in calls] == [20, 20, 5]
    assert len(foods) == 45


def test_fetch_foods_bad_key_gives_clear_message(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: FakeResponse([], status=403))
    with pytest.raises(AcquireError, match="API key was rejected"):
        fetch_foods([1], api_key="wrong")


def test_fetch_foods_no_internet(monkeypatch):
    def fail(*a, **k):
        raise requests.exceptions.ConnectionError("offline")

    monkeypatch.setattr(requests, "get", fail)
    with pytest.raises(AcquireError, match="Could not reach"):
        fetch_foods([1], api_key="test")


def test_fetch_foods_reports_missing_ids(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: FakeResponse([{"fdcId": 1}]))
    with pytest.raises(AcquireError, match=r"\[2\]"):
        fetch_foods([1, 2], api_key="test")


def test_load_foods_uses_cache_without_calling_api(tmp_path, monkeypatch):
    cache = tmp_path / "raw.json"
    cache.write_text(json.dumps([{"fdcId": 1}, {"fdcId": 2}, {"fdcId": 3}]))

    def should_not_be_called(*a, **k):
        raise AssertionError("API was called even though the cache had the data")

    monkeypatch.setattr(acquire, "fetch_foods", should_not_be_called)
    foods = load_foods([1, 3], cache_path=str(cache))
    assert [f["fdcId"] for f in foods] == [1, 3]


def test_load_foods_downloads_when_cache_incomplete(tmp_path, monkeypatch):
    cache = tmp_path / "raw.json"
    cache.write_text(json.dumps([{"fdcId": 1}]))
    monkeypatch.setattr(acquire, "get_api_key", lambda: "test")
    monkeypatch.setattr(acquire, "fetch_foods", lambda ids, key: [{"fdcId": i} for i in ids])

    foods = load_foods([1, 2], cache_path=str(cache))
    assert len(foods) == 2
    assert len(json.loads(cache.read_text())) == 2  # cache was updated
