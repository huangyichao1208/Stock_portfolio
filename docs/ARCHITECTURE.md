# Architecture

## Current structure

| Path | Purpose |
| --- | --- |
| `main.py` | `Invest7Server` creates the Flask app and handles the web pages |
| `templates/` | HTML templates |
| `static/` | Images and other static files |
| `tests/` | Automated tests |

`Invest7Server.register_routes()` lists every URL and the method that handles it. For example, `/` calls `index()`, which renders `templates/index.html`.

Each `Invest7Server` creates its own Flask app. Tests use this to run on a separate app.

## Planned layers

Only the web layer in `main.py` exists today. The other layers are a proposed design and will be added when a feature needs them. Each layer may call the ones below it, but never the ones above.

| Layer | Responsible for | Must not |
| --- | --- | --- |
| `main.py` | Reading forms and showing pages | Calculate money or call a price API |
| `services` | Coordinating a workflow and committing to the database | Handle HTML |
| `models` | Business rules and database tables | Access the network or web pages |
| `providers` | Fetching prices from one external source | Know what a portfolio is |
