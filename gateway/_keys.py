from __future__ import annotations

from aiohttp import web, ClientSession

from .cache import ResponseCache
from .config import Config
from .load_balancer import LoadBalancer
from .throttle import Throttler

# Typed keys for application state (aiohttp 3.14+ recommendation).
app_config_key = web.AppKey("config", Config)
app_throttler_key = web.AppKey("throttler", Throttler)
app_cache_key = web.AppKey("cache", ResponseCache)
app_lb_key = web.AppKey("load_balancer", LoadBalancer)
app_session_key = web.AppKey("client_session", ClientSession)
