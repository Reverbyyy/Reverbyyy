# Async API Gateway / Reverse Proxy

[![CI](https://github.com/<your-username>/api-gateway/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/<your-username>/api-gateway/actions/workflows/ci.yml)
[![PyPI version](https://badge.fury.io/py/api-gateway.svg)](https://pypi.org/project/api-gateway/)
[![Python versions](https://img.shields.io/pypi/pyversions/api-gateway.svg)](https://pypi.org/project/api-gateway/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

An asynchronous HTTP reverse proxy / API gateway built with [aiohttp](https://docs.aiohttp.org/). It sits in front of your backend services and provides:

* **Load balancing** — round-robin, least-connections, or random selection across multiple upstreams
* **Response caching** — in-memory TTL cache with LRU eviction for cacheable GET responses
* **JWT authentication** — `Authorization: Bearer <token>` validation with configurable exempt paths
* **Request throttling** — per-client token bucket rate limiting (keyed by API key or client IP)
* **Resilience** — timeouts, 502/504 error mapping, `X-Forwarded-*` headers

## Project layout

```
api-gateway/
  gateway/
    __init__.py      Package exports
    _keys.py         Typed aiohttp app/request keys
    config.py        Configuration (dataclasses, env-variable loading)
    load_balancer.py Upstream selection strategies
    cache.py         TTL + LRU response cache
    throttle.py      Per-client token bucket throttler
    auth.py          JWT authentication middleware
    proxy.py         Core reverse-proxy handler
    app.py           aiohttp application factory
    main.py          Application entry point
  tests/             pytest suite
  examples/upstream.py  Example echo upstream for local demos
  .github/workflows/ci.yml  GitHub Actions CI
```

## Installation

```bash
# Clone the repository
git clone https://github.com/<your-username>/api-gateway.git
cd api-gateway

# Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# Install in editable mode with dev dependencies
pip install -e ".[dev]"
```

## Running

### Directly

```bash
# Start a sample upstream (echoes request info)
python examples/upstream.py   # listens on :9001

# In another terminal, start the gateway
python -m gateway.main        # listens on :8080
```

### With Docker Compose

```bash
docker compose up --build
```

The gateway is available at `http://localhost:8080`, proxying to the sample upstream at `:9001`.

### Configuration via environment variables

| Variable | Default | Meaning |
|----------|---------|---------|
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8080` | Bind port |
| `UPSTREAMS` | `http://127.0.0.1:9001` | Comma-separated backend URLs |
| `LB_STRATEGY` | `round_robin` | `round_robin`, `least_connections`, or `random` |
| `JWT_SECRET` | `change-me-in-production` | HMAC secret for token validation |
| `JWT_ALGORITHM` | `HS256` | JWT algorithm |
| `JWT_REQUIRED` | `true` | Enforce authentication globally |
| `JWT_EXEMPT_PATHS` | `/health,/ready,/docs` | Paths that skip auth |
| `CACHE_ENABLED` | `true` | Enable response caching |
| `CACHE_TTL` | `60` | Cache TTL in seconds |
| `CACHE_MAX_SIZE` | `1000` | Max cached responses |
| `THROTTLE_ENABLED` | `true` | Enable rate limiting |
| `THROTTLE_REQUESTS` | `100` | Requests per window |
| `THROTTLE_WINDOW` | `60` | Window in seconds |
| `THROTTLE_KEY_HEADER` | `X-API-Key` | Header used to identify clients |
| `REQUEST_TIMEOUT` | `30` | Upstream timeout (seconds) |
| `LOG_LEVEL` | `INFO` | Logging level |

## How it works

Middleware order (outer → inner):

1. **Throttling** — rejects over-limit clients with `429` before any upstream work.
2. **JWT auth** — validates `Authorization: Bearer <token>`; exempt paths skip it.
3. **Proxy handler** — checks the response cache, selects an upstream via the load balancer, forwards the request, optionally stores cacheable responses, and returns the upstream response with `X-Cache: HIT/MISS` and `X-Upstream` headers.

## Quick examples

### Generate and use a JWT

```bash
python - <<'EOF'
import jwt
token = jwt.encode({"sub": "alice", "role": "admin"}, "dev-secret-change-me", algorithm="HS256")
print(token)
EOF

curl -i http://localhost:8080/api/users \
  -H "Authorization: Bearer <PASTE_TOKEN>"
```

### Observe caching and load balancing

```bash
# Cache miss → upstream
curl -i http://localhost:8080/api/data
# Cache hit → served from gateway cache
curl -i http://localhost:8080/api/data
```

Responses include `X-Cache`, `X-Upstream`, and `X-Proxy-Latency-MS` headers.

## Development

Use the provided `Makefile` for common tasks:

```bash
make install   # install package + dev deps
make lint      # run ruff lint
make format    # auto-format code
make test      # run pytest suite
make ci        # run lint + format check + tests
make run       # start the gateway
make run-upstream  # start the sample upstream
```

## Testing

```bash
pytest
```

CI runs on every push and pull request across Python 3.9–3.13 via GitHub Actions.

## License

MIT — see [LICENSE](LICENSE).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to submit pull requests, and
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for our community standards.
