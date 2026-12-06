from __future__ import annotations

import time

import pytest

from gateway.cache import CacheEntry, ResponseCache


def test_get_and_set():
    cache = ResponseCache(ttl=60, max_size=10)
    assert cache.get("k") is None
    cache.set("k", CacheEntry(200, {}, b"hello", time.monotonic() + 60))
    entry = cache.get("k")
    assert entry is not None
    assert entry.status == 200
    assert entry.body == b"hello"


def test_entry_expires_after_ttl():
    cache = ResponseCache(ttl=60, max_size=10)
    cache.set(
        "k",
        CacheEntry(200, {}, b"hello", time.monotonic() - 1),  # already expired
    )
    assert cache.get("k") is None


def test_lru_eviction():
    cache = ResponseCache(ttl=60, max_size=2)
    now = time.monotonic()
    cache.set("a", CacheEntry(200, {}, b"a", now + 60))
    cache.set("b", CacheEntry(200, {}, b"b", now + 60))
    cache.set("c", CacheEntry(200, {}, b"c", now + 60))
    assert cache.get("a") is None
    assert cache.get("b") is not None
    assert cache.get("c") is not None
