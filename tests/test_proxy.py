from __future__ import annotations

import jwt
from aiohttp import web
from aiohttp.test_utils import TestServer

from gateway.app import build_app
from gateway.config import Config, Upstream

TOKEN = jwt.encode(
    {"sub": "test-user"}, "test-secret-that-is-long-enough-for-hs256-signing", algorithm="HS256"
)


async def _auth_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {TOKEN}"}


async def _upstream_handler(request: web.Request):
    return web.json_response(
        {"method": request.method, "path": str(request.rel_url)}
    )


async def test_proxy_forwards_request_and_marks_cache_miss(aiohttp_client):
    upstream = TestServer(web.Application())
    upstream.app.router.add_get("/{tail:.*}", _upstream_handler)
    await upstream.start_server()
    try:
        config = Config(
            jwt_secret="test-secret-that-is-long-enough-for-hs256-signing",
            upstreams=[Upstream(url=upstream.make_url("/"))],
            cache_enabled=True,
            cache_ttl=60,
        )
        client = await aiohttp_client(build_app(config))

        # First request: forwarded to upstream, marked as a cache MISS.
        resp = await client.get("/foo/bar", params={"q": "1"}, headers=await _auth_headers())
        assert resp.status == 200
        assert resp.headers.get("X-Cache") == "MISS"
        data = await resp.json()
        assert data["method"] == "GET"
        assert "/foo/bar" in data["path"]

        # Second identical request: served from cache, marked as a cache HIT.
        resp2 = await client.get("/foo/bar", params={"q": "1"}, headers=await _auth_headers())
        assert resp2.status == 200
        assert resp2.headers.get("X-Cache") == "HIT"
        assert await resp2.json() == data
    finally:
        await upstream.close()


async def test_bad_gateway_when_upstream_unreachable(aiohttp_client):
    config = Config(
        jwt_secret="test-secret-that-is-long-enough-for-hs256-signing",
        upstreams=[Upstream(url="http://127.0.0.1:1")],
        request_timeout=3,
    )
    client = await aiohttp_client(build_app(config))
    resp = await client.get("/anything", headers=await _auth_headers())
    assert resp.status == 502
