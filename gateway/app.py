from __future__ import annotations

from typing import Optional

from aiohttp import web, ClientSession

from ._keys import (
    app_cache_key,
    app_config_key,
    app_lb_key,
    app_session_key,
    app_throttler_key,
)
from .auth import jwt_middleware
from .cache import ResponseCache
from .config import Config
from .load_balancer import LoadBalancer, build_load_balancer
from .proxy import ProxyHandler
from .throttle import Throttler


async def _client_session_ctx(app: web.Application):
    """Open a shared client session at startup and close it at shutdown."""
    app[app_session_key] = ClientSession()
    yield
    await app[app_session_key].close()


async def _health(_request: web.Request):
    return web.json_response({"status": "ok"})


def build_app(config: Optional[Config] = None) -> web.Application:
    """Create and wire the aiohttp application."""
    config = config or Config()

    throttler: Optional[Throttler] = None
    if config.throttle_enabled:
        throttler = Throttler(
            requests=config.throttle_requests, window=config.throttle_window
        )

    cache: Optional[ResponseCache] = None
    if config.cache_enabled:
        cache = ResponseCache(ttl=config.cache_ttl, max_size=config.cache_max_size)

    app = web.Application(middlewares=[jwt_middleware(config)])
    app[app_config_key] = config
    app[app_throttler_key] = throttler
    app[app_cache_key] = cache
    app[app_lb_key] = build_load_balancer(config.lb_strategy)

    app.cleanup_ctx.append(_client_session_ctx)

    proxy = ProxyHandler(
        app=app,
        config=config,
        load_balancer=app[app_lb_key],
        cache=cache,
        throttler=throttler,
    )

    # Health/readiness are exempt from auth via jwt_middleware's exempt list.
    app.router.add_get("/health", _health)
    app.router.add_get("/ready", _health)
    # Catch-all reverse proxy route. Registered last so static routes win.
    app.router.add_route("*", "/{tail:.*}", proxy.handle)
    return app
