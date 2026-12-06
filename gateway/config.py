from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List


def _env_list(name: str, default: List[str]) -> List[str]:
    """Parse a comma-separated environment variable into a list of strings."""
    raw = os.getenv(name)
    if not raw:
        return list(default)
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Upstream:
    """A single backend server behind the gateway."""

    url: str
    weight: int = 1


@dataclass(frozen=True)
class Config:
    """Runtime configuration for the API gateway.

    Every field can be overridden through environment variables (see
    :meth:`from_env`) which makes the gateway friendly to 12-factor /
    container deployments.
    """

    host: str = "0.0.0.0"
    port: int = 8080
    upstreams: List[Upstream] = field(
        default_factory=lambda: [Upstream("http://127.0.0.1:9001")]
    )
    lb_strategy: str = "round_robin"  # round_robin | least_connections | random
    jwt_secret: str = field(
        default_factory=lambda: os.getenv("JWT_SECRET", "change-me-in-production")
    )
    jwt_algorithm: str = "HS256"
    jwt_required: bool = True
    jwt_exempt_paths: List[str] = field(
        default_factory=lambda: _env_list(
            "JWT_EXEMPT_PATHS", ["/health", "/ready", "/docs"]
        )
    )
    cache_enabled: bool = True
    cache_ttl: int = 60            # seconds
    cache_max_size: int = 1000     # max cached responses (LRU eviction)
    throttle_enabled: bool = True
    throttle_requests: int = 100   # requests per window
    throttle_window: float = 60.0  # window in seconds
    throttle_key_header: str = "X-API-Key"
    request_timeout: float = 30.0
    cacheable_methods: tuple = ("GET", "HEAD")  # upstream request timeout (seconds)

    @classmethod
    def from_env(cls) -> Config:
        """Build configuration from environment variables."""
        upstreams = [
            Upstream(url=item.strip())
            for item in os.getenv("UPSTREAMS", "http://127.0.0.1:9001").split(",")
            if item.strip()
        ]
        return cls(
            host=os.getenv("HOST", "0.0.0.0"),
            port=int(os.getenv("PORT", "8080")),
            upstreams=upstreams,
            lb_strategy=os.getenv("LB_STRATEGY", "round_robin"),
            jwt_secret=os.getenv("JWT_SECRET", "change-me-in-production"),
            jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
            jwt_required=os.getenv("JWT_REQUIRED", "true").lower() == "true",
            jwt_exempt_paths=_env_list(
                "JWT_EXEMPT_PATHS", ["/health", "/ready", "/docs"]
            ),
            cache_enabled=os.getenv("CACHE_ENABLED", "true").lower() == "true",
            cache_ttl=int(os.getenv("CACHE_TTL", "60")),
            cache_max_size=int(os.getenv("CACHE_MAX_SIZE", "1000")),
            throttle_enabled=os.getenv("THROTTLE_ENABLED", "true").lower() == "true",
            throttle_requests=int(os.getenv("THROTTLE_REQUESTS", "100")),
            throttle_window=float(os.getenv("THROTTLE_WINDOW", "60")),
            throttle_key_header=os.getenv("THROTTLE_KEY_HEADER", "X-API-Key"),
            request_timeout=float(os.getenv("REQUEST_TIMEOUT", "30")),
        )
