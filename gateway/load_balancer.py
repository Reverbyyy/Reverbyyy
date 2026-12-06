from __future__ import annotations

import random
from abc import ABC, abstractmethod
from typing import List, Optional

from .config import Upstream


class LoadBalancer(ABC):
    """Select an upstream server for each proxied request."""

    @abstractmethod
    def select(self, upstreams: List[Upstream]) -> Optional[Upstream]:
        """Pick one upstream from *upstreams*, or ``None`` if the list is empty."""

    def release(self, url: str) -> None:
        """Called after a proxied request finishes (default: no-op)."""


class RoundRobinLoadBalancer(LoadBalancer):
    """Distribute requests evenly across upstreams in a rotating order."""

    def __init__(self) -> None:
        self._index = 0

    def select(self, upstreams: List[Upstream]) -> Optional[Upstream]:
        if not upstreams:
            return None
        upstream = upstreams[self._index % len(upstreams)]
        self._index += 1
        return upstream


class RandomLoadBalancer(LoadBalancer):
    """Pick a uniformly random upstream for every request."""

    def select(self, upstreams: List[Upstream]) -> Optional[Upstream]:
        if not upstreams:
            return None
        return random.choice(upstreams)


class LeastConnectionsLoadBalancer(LoadBalancer):
    """Route to the upstream with the fewest in-flight requests."""

    def __init__(self) -> None:
        self._connections: dict[str, int] = {}

    def select(self, upstreams: List[Upstream]) -> Optional[Upstream]:
        if not upstreams:
            return None
        upstream = min(upstreams, key=lambda u: self._connections.get(u.url, 0))
        self._connections[upstream.url] = self._connections.get(upstream.url, 0) + 1
        return upstream

    def release(self, url: str) -> None:
        if url in self._connections:
            self._connections[url] = max(0, self._connections[url] - 1)


def build_load_balancer(strategy: str) -> LoadBalancer:
    strategies = {
        "round_robin": RoundRobinLoadBalancer,
        "random": RandomLoadBalancer,
        "least_connections": LeastConnectionsLoadBalancer,
    }
    try:
        return strategies[strategy]()
    except KeyError as exc:
        raise ValueError(f"Unknown load balancing strategy: {strategy}") from exc
