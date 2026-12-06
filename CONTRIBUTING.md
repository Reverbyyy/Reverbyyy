# Contributing to api-gateway

Thank you for considering contributing to **api-gateway**! This project is an
asynchronous HTTP reverse proxy / API gateway built with [aiohttp](https://docs.aiohttp.org/).

## How to contribute

### 1. Fork and clone

```bash
git clone https://github.com/<your-username>/api-gateway.git
cd api-gateway
```

### 2. Set up a development environment

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -e ".[dev]"
```

### 3. Make your changes

Create a feature branch:

```bash
git checkout -b feature/your-feature-name
```

### 4. Run the checks

```bash
# Lint
ruff check gateway tests
ruff format --check gateway tests

# Tests
pytest -v
```

### 5. Commit and push

```bash
git add .
git commit -m "feat: describe your change"
git push origin feature/your-feature-name
```

Then open a pull request against `main`.

## Code style

- Follow [PEP 8](https://peps.python.org/pep-0008/).
- Use type hints on all public functions.
- Keep docstrings in [numpydoc](https://numpydoc.readthedocs.io/) style.
- Run `ruff check` and `ruff format` before submitting.

## Reporting issues

Use the GitHub issue tracker. Include:
- Python version
- aiohttp version
- Steps to reproduce
- Expected vs actual behavior

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
