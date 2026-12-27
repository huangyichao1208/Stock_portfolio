# Invest7

[![CI](https://github.com/huangyichao1208/Stock_portfolio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/huangyichao1208/Stock_portfolio/actions/workflows/ci.yml)

An investment portfolio website built with Python and Flask.

This is my independent rewrite of a group course project.

**Status:** early development. Users can register, log in, log out, and add, list, view, rename, and delete their own portfolios. They can buy and sell stocks at a fixed price of $175.00 and see their holdings and transaction history. Real stock prices are not available yet.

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
| `wsgi.py` | Starts the site under Gunicorn on a server |
| `user_service.py` | Registers new users and checks logins |
| `portfolio_service.py` | Lists, creates, renames, and deletes portfolios, and buys and sells stocks |
| `user.py` | The `User` model, including password hashing |
| `portfolio.py` | The `Portfolio` model |
| `transaction.py` | The `Transaction` model, one past buy or sell |
| `price_provider.py` | Returns the price of a stock, which is fixed for now |
| `database.py` | The database object shared by all models |
| `templates/` | HTML pages, which all extend `base.html` |
| `static/` | The stylesheet (`style.css`), the script for the price button (`price.js`), and logo images |
| `tests/` | Automated tests |
| `deploy/` | systemd and nginx settings and the update script for a server |
| `docs/` | Requirements and architecture documents |

## Documentation

- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
