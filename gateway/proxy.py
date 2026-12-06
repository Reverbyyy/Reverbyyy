from __future__ import annotations

import asyncio
import time
from typing import Optional

from aiohttp import ClientError, ClientSession, ClientTimeout, web

from ._keys import app_session_key
from .cache import CacheEntry, ResponseCache
from .config import Config
from .load_balancer import LeastConnectionsLoadBalancer, LoadBalancer
from .throttle import Throttler


# Headers that must never be forwarded to or from an upstream (RFC 7230
# hop-by-hop headers plus a few extras), because aiohttp manages them.
HOP_BY_HOP_HEADERS = frozenset(
    {
        "connection",
        "keep-alive",
        "proxy-authenticate",
        "proxy-authorization",
        "te",
        "trailers",
        "transfer-encoding",
        "upgrade",
        "proxy-connection",
        "http2-settings",
        "content-length",
    }
)


def client_headers(request: web.Request) -> dict[str, str]:
    """Build the header map forwarded to the upstream server."""
    headers: dict[str, str] = {}
    for name, value in request.headers.items():
        if name.lower() in HOP_BY_HOP_HEADERS:
            continue
        headers[name] = value

    remote = request.remote or ""
    forwarded_for = request.headers.get("X-Forwarded-For")
    headers["X-Forwarded-For"] = f"{forwarded_for}, {remote}" if forwarded_for else remote
    headers["X-Forwarded-Proto"] = request.url.scheme
    headers["X-Forwarded-Host"] = request.host
    headers["Via"] = "1.1 api-gateway"
    return headers


class ProxyHandler:
    """Core reverse-proxy logic: throttle, cache, balance, forward."""

    def __init__(
        self,
        app: web.Application,
        config: Config,
        load_balancer: LoadBalancer,
        cache: Optional[ResponseCache],
        throttler: Optional[Throttler],
    ) -> None:
        self._app = app
        self._config = config
        self._lb = load_balancer
        self._cache = cache
        self._throttler = throttler

    @property
    def _session(self) -> ClientSession:
        return self._app[app_session_key]

    async def handle(self, request: web.Request) -> web.StreamResponse:
        start = time.monotonic()

        # --- 1. Throttling (fail fast before auth/upstream work) ---
        if self._throttler is not None and self._config.throttle_enabled:
            key = (
                request.headers.get(self._config.throttle_key_header)
                or request.remote
                or "anonymous"
            )
            allowed, retry_after = self._throttler.allow(key)
            if not allowed:
                return web.json_response(
                    {"error": "rate limit exceeded", "retry_after": retry_after},
                    status=429,
                    headers={"Retry-After": str(max(1, int(retry_after) + 1))},
                )

        # --- 2. Cache lookup ---
        cache_key: Optional[str] = None
        if (
            self._cache is not None
            and self._config.cache_enabled
            and request.method in self._config.cacheable_methods
        ):
            cache_key = self._cache.make_key(
                request.method, str(request.url), request.headers
            )
            entry = self._cache.get(cache_key)
            if entry is not None:
                return self._cached_response(entry)

        # --- 3. Upstream selection ---
        upstream = self._lb.select(self._config.upstreams)
        if upstream is None:
            return web.json_response({"error": "no upstream available"}, status=503)

        target_url = str(upstream.url).rstrip("/") + str(request.rel_url)
        try:
            resp = await self._session.request(
                method=request.method,
                url=target_url,
                headers=client_headers(request),
                data=await request.read()
                if request.method not in ("GET", "HEAD")
                else None,
                timeout=ClientTimeout(total=self._config.request_timeout),
                allow_redirects=False,
            )
            body = await resp.read()

            response_headers = {
                k: v
                for k, v in resp.headers.items()
                if k.lower() not in HOP_BY_HOP_HEADERS
            }

            # --- 4. Cache store (cacheable GET responses only) ---
            if (
                cache_key is not None
                and self._cache is not None
                and resp.status == 200
                and request.method == "GET"
            ):
                cache_control = response_headers.get("Cache-Control", "")
                if not any(
                    directive in cache_control
                    for directive in ("no-store", "private", "no-cache")
                ):
                    entry = CacheEntry(
                        status=resp.status,
                        headers=response_headers,
                        body=body,
                        expires_at=time.monotonic() + self._config.cache_ttl,
                    )
                    self._cache.set(cache_key, entry)

            # --- 5. Downstream response ---
            response = web.Response(
                status=resp.status,
                body=body,
                headers=response_headers,
            )
            response.headers["X-Cache"] = "MISS"
            response.headers["X-Upstream"] = str(upstream.url)
            response.headers["X-Proxy-Latency-MS"] = str(
                int((time.monotonic() - start) * 1000)
            )
            return response
        except asyncio.TimeoutError:
            return web.json_response({"error": "upstream request timed out"}, status=504)
        except ClientError:
            return web.json_response({"error": "bad gateway"}, status=502)
        except Exception:  # noqa: BLE001 - gateway must never crash on bad upstream
            return web.json_response({"error": "bad gateway"}, status=502)
        finally:
            # Track connection lifetime for least-connections balancing.
            if isinstance(self._lb, LeastConnectionsLoadBalancer):
                self._lb.release(upstream.url)

    def _cached_response(self, entry: CacheEntry) -> web.Response:
        headers = {
            k: v
            for k, v in entry.headers.items()
            if k.lower() not in HOP_BY_HOP_HEADERS
        }
        response = web.Response(status=entry.status, body=entry.body, headers=headers)
        response.headers["X-Cache"] = "HIT"
        response.headers["X-Upstream"] = "cache"
        return response
