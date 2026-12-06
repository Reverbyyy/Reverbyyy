from __future__ import annotations

import os

from aiohttp import web


async def echo(request: web.Request):
    """Echo back the request so proxy behaviour is easy to observe."""
    body = await request.read()
    return web.json_response(
        {
            "method": request.method,
            "path": str(request.rel_url),
            "headers": dict(request.headers),
            "body": body.decode(errors="replace"),
        }
    )


def main() -> None:
    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", echo)
    web.run_app(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "9001")),
    )


if __name__ == "__main__":
    main()
