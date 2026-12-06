from __future__ import annotations

import pytest

from gateway.config import Upstream
from gateway.load_balancer import (
    LeastConnectionsLoadBalancer,
    RandomLoadBalancer,
    RoundRobinLoadBalancer,
    build_load_balancer,
)

UPSTREAMS = [
    Upstream("http://a:1"),
    Upstream("http://b:2"),
    Upstream("http://c:3"),
]


def test_round_robin_cycles_evenly():
    lb = RoundRobinLoadBalancer()
    selected = [lb.select(UPSTREAMS).url for _ in range(6)]
    assert selected == ["http://a:1", "http://b:2", "http://c:3"] * 2


def test_random_picks_from_list():
    lb = RandomLoadBalancer()
    for _ in range(50):
        assert lb.select(UPSTREAMS) in UPSTREAMS


def test_least_connections_picks_emptiest():
    lb = LeastConnectionsLoadBalancer()
    assert lb.select(UPSTREAMS).url == "http://a:1"
    assert lb.select(UPSTREAMS).url == "http://b:2"
    lb.release("http://a:1")
    # a is back to 0 connections, so it wins again over b (1) and c (1).
    assert lb.select(UPSTREAMS).url == "http://a:1"


def test_empty_upstreams_returns_none():
    for lb in (RoundRobinLoadBalancer(), RandomLoadBalancer(), LeastConnectionsLoadBalancer()):
        assert lb.select([]) is None


def test_build_load_balancer_unknown_strategy():
    with pytest.raises(ValueError):
        build_load_balancer("not-a-strategy")
