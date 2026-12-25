# Invest7

[![CI](https://github.com/huangyichao1208/Stock_portfolio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/huangyichao1208/Stock_portfolio/actions/workflows/ci.yml)

An investment portfolio website built with Python and Flask.

This is my independent rewrite of a group course project.

**Status:** early development. Visitors can register an account. Login and portfolios are not available yet.

## Getting started

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs the right Python version and all dependencies.

1. Install the dependencies:

   ```bash
   uv sync
   ```

2. Create your local settings file:

   ```bash
   cp .env.example .env
   ```

   Generate a secret key, then paste it after `SECRET_KEY=` in `.env`:

   ```bash
   uv run python -c "import secrets; print(secrets.token_hex(32))"
   ```

3. Start the site, then open <http://127.0.0.1:5000>:

   ```bash
   uv run main.py
   ```

   The first run creates a local SQLite database at `portfolio.db` in the project folder.

## Running the tests

```bash
uv run pytest
```

## Project structure

| Path | What it contains |
| --- | --- |
| `main.py` | Starts the site and connects each URL to a page |
| `user_service.py` | Checks the registration rules and saves new users |
| `user.py` | The `User` model, including password hashing |
| `database.py` | The database object shared by all models |
| `templates/` | HTML pages, which all extend `base.html` |
| `static/` | The stylesheet (`style.css`) and logo images |
| `tests/` | Automated tests |
| `docs/` | Requirements and architecture documents |

## Documentation

- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
