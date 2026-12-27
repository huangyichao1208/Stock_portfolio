# Invest7

[![CI](https://github.com/huangyichao1208/Stock_portfolio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/huangyichao1208/Stock_portfolio/actions/workflows/ci.yml)

An investment portfolio website built with Python and Flask. Users practice buying and selling US stocks at real prices, with virtual cash.

This is my independent rewrite of a group course project.

**Live demo:** <http://24.144.86.44>

Open the link on any computer or phone and register an account to try it. The demo does not use HTTPS yet, so please choose a password that you don't use anywhere else.

## Features

- **Accounts:** register, log in, and log out.
- **Portfolios:** add, view, rename, and delete your own portfolios.
- **Trading:** buy and sell US stocks at prices from Finnhub, with Yahoo Finance as a backup.
- **Tracking:** see holdings, profit and loss, and transaction history.
- **Responsive design:** pages adapt to both computer and phone screens.
- **CI/CD:** GitHub Actions runs the tests on every pull request. After a merge into `main`, it runs them again and deploys to the server only if they pass.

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

   Optional: get a free API key from [Finnhub](https://finnhub.io) and paste it after `FINNHUB_API_KEY=`. Without it, the site gets every price from Yahoo Finance.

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
| `price_provider.py` | Gets the price of a stock from Finnhub or Yahoo Finance |
| `database.py` | The database object shared by all models |
| `templates/` | HTML pages, which all extend `base.html` |
| `static/` | The stylesheet (`style.css`), the script for the price button (`price.js`), and logo images |
| `tests/` | Automated tests |
| `deploy/` | systemd and nginx settings and the update script for a server |
| `docs/` | Requirements and architecture documents |

## Documentation

- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
