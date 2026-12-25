# Invest7

[![CI](https://github.com/huangyichao1208/Stock_portfolio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/huangyichao1208/Stock_portfolio/actions/workflows/ci.yml)

An investment portfolio website built with Python and Flask.

This is my independent rewrite of a group course project.

**Status:** early development. The project currently has a placeholder home page, a first test, and continuous integration.

## Getting started

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs the right Python version and all dependencies.

1. Install the dependencies:

   ```bash
   uv sync
   ```

2. Start the site, then open <http://127.0.0.1:5000>:

   ```bash
   uv run main.py
   ```

## Running the tests

```bash
uv run pytest
```

## Documentation

- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
