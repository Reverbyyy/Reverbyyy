from __future__ import annotations

import time

from gateway.throttle import Throttler


def test_bucket_rejects_after_capacity():
    throttler = Throttler(requests=3, window=1.0)
    assert throttler.allow("a")[0] is True
    assert throttler.allow("a")[0] is True
    assert throttler.allow("a")[0] is True
    allowed, retry_after = throttler.allow("a")
    assert allowed is False
    assert retry_after > 0


def test_keys_are_isolated():
    throttler = Throttler(requests=1, window=1.0)
    assert throttler.allow("a")[0] is True
    assert throttler.allow("b")[0] is True
    assert throttler.allow("a")[0] is False


def test_tokens_refill_over_time():
    throttler = Throttler(requests=1, window=1.0)
    assert throttler.allow("a")[0] is True
    assert throttler.allow("a")[0] is False
    time.sleep(1.1)
    assert throttler.allow("a")[0] is True
