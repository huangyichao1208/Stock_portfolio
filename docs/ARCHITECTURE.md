# Architecture

## Current structure

| Path | Purpose |
| --- | --- |
| `main.py` | `PortfolioServer` creates the Flask app and handles the web pages |
| `wsgi.py` | Creates the app for Gunicorn, without debug mode |
| `user_service.py` | `UserService` registers users, checks logins, and finds users by id |
| `portfolio_service.py` | `PortfolioService` lists, creates, renames, and deletes a user's portfolios, buys and sells stocks, and calculates the amounts on the detail page |
| `user.py` | `User` is the `users` table and handles password hashing |
| `portfolio.py` | `Portfolio` is the `portfolios` table. Each row belongs to one user |
| `transaction.py` | `Transaction` is the `transactions` table. Each row is one past buy or sell in one portfolio |
| `price_provider.py` | `PriceProvider` returns the price of a stock. It asks `FinnhubProvider` first and `YahooProvider` second |
| `database.py` | `db`, the SQLAlchemy object shared by all models |
| `templates/` | HTML templates. `base.html` holds the shared header and footer, and the other pages extend it |
| `static/` | Images, `style.css`, the shared stylesheet, and `price.js`, which fills in the price on the Buy and Sell pages |
| `deploy/` | The systemd service, nginx site, and update script used on a server |
| `tests/` | Automated tests |

`PortfolioServer.register_routes()` lists every URL and the method that handles it. For example, `/` calls `index()`, which renders `templates/index.html`.

Each `PortfolioServer` creates its own Flask app and accepts a secret key, a database URI, and a price provider. `main.py` and `wsgi.py` read `SECRET_KEY` from the environment or a local `.env` file. Tests pass their own value. The site uses a SQLite file, `portfolio.db`, in the project root. Tests use an in-memory database, so they never change real data, and a fake price provider, so they never use the network.

`PriceProvider` remembers each price for 60 seconds, and skips a price source for 30 seconds after it fails. Both are kept in memory, which is enough because Gunicorn runs one worker. If there is no price, it raises `SymbolNotFound`, `NotUSStock`, or `PriceUnavailable`, and `PortfolioService` turns that into a message. A price is always looked up before a trade locks the database.

Holdings have no table. `PortfolioService` calculates them from the transactions, so the holdings and the history can never disagree.

## Layers

Each layer may call the ones below it, but never the ones above.

| Layer | Responsible for | Must not |
| --- | --- | --- |
| `main.py` | Reading forms and showing pages | Calculate money or call a price API |
| `user_service.py`, `portfolio_service.py` | Coordinating a workflow and committing to the database | Handle HTML |
| Models (`user.py`, `portfolio.py`, `transaction.py`) | Business rules and database tables | Access the network or web pages |
| `price_provider.py` | Finding the price of a stock from the external price sources | Know what a portfolio is |
