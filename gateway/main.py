from __future__ import annotations

import logging
import os

from aiohttp import web

from .app import build_app
from .config import Config

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

log = logging.getLogger("api-gateway")


def main() -> None:
    config = Config.from_env()
    app = build_app(config)
    log.info(
        "Starting API gateway on %s:%d with %d upstream(s)",
        config.host,
        config.port,
        len(config.upstreams),
    )
    web.run_app(app, host=config.host, port=config.port)


if __name__ == "__main__":
    main()
