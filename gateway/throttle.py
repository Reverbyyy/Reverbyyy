from __future__ import annotations

import time
from typing import Optional


class TokenBucket:
    """Token bucket rate limiter.

    Tokens are added at a constant *rate* (tokens per second) up to
    *capacity*. Each call to :meth:`consume` tries to remove one token.
    """

    def __init__(self, rate: float, capacity: int) -> None:
        self.rate = rate
        self.capacity = float(capacity)
        self._tokens = float(capacity)
        self._last = time.monotonic()
        self._touched = self._last

    def consume(self, tokens: int = 1) -> bool:
        now = time.monotonic()
        # Refill tokens based on elapsed time.
        self._tokens = min(
            self.capacity,
            self._tokens + (now - self._last) * self.rate,
        )
        self._last = now
        self._touched = now
        if self._tokens >= tokens:
            self._tokens -= tokens
            return True
        return False

    def retry_after(self) -> float:
        """Seconds until at least one token becomes available."""
        if self._tokens >= 1.0:
            return 0.0
        return max(0.0, (1.0 - self._tokens) / self.rate)

    @property
    def idle_for(self) -> float:
        return time.monotonic() - self._touched


class Throttler:
    """Per-client-key token bucket throttler.

    The client key is typically an API key or the client IP address.
    """

    def __init__(self, requests: int, window: float) -> None:
        self.rate = requests / window
        self.capacity = requests
        self._buckets: dict[str, TokenBucket] = {}

    def allow(self, key: str) -> tuple[bool, float]:
        bucket = self._buckets.get(key)
        if bucket is None:
            bucket = TokenBucket(rate=self.rate, capacity=self.capacity)
            self._buckets[key] = bucket
        allowed = bucket.consume(1)
        return allowed, bucket.retry_after()

    def prune(self, max_idle: float = 300.0) -> None:
        """Drop buckets for clients that have been idle for *max_idle* seconds."""
        stale = [key for key, bucket in self._buckets.items() if bucket.idle_for > max_idle]
        for key in stale:
            del self._buckets[key]
