import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, abort, redirect, render_template, request, session, url_for
from flask_wtf import CSRFProtect

from database import db
from portfolio_service import PortfolioService
from price_provider import PriceProvider
from user_service import UserService

# An absolute path, so the site uses the same file wherever it is started from.
DATABASE_PATH = Path(__file__).resolve().parent / "portfolio.db"


def load_secret_key():
    """Return SECRET_KEY from the environment, or stop with a clear message."""
    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        raise SystemExit("SECRET_KEY is not set. Add it to your .env file (see .env.example).")
    return secret_key


def format_money(amount):
    """Return an amount as text, such as $1,234.50 or -$20.00. An unknown amount is a dash."""
    if amount is None:
        return "—"
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,.2f}"


class PortfolioServer:
    """Create the Flask app and connect each URL to a method."""

    def __init__(
        self, secret_key, database_uri=f"sqlite:///{DATABASE_PATH}", price_provider=None
    ):
        self.app = Flask(__name__)
        self.app.config["SECRET_KEY"] = secret_key
        self.app.config["SQLALCHEMY_DATABASE_URI"] = database_uri
        db.init_app(self.app)
        with self.app.app_context():
            db.create_all()

        # Reject every POST that does not carry the hidden token from one of our own forms.
        CSRFProtect(self.app)

        self.user_service = UserService()
        self.portfolio_service = PortfolioService(price_provider or PriceProvider())
        self.app.context_processor(self.template_variables)
        # Lets a template write {{ amount | money }}.
        self.app.add_template_filter(format_money, "money")
        self.register_routes()

    def register_routes(self):
        """List every URL in one place."""
        self.app.add_url_rule("/", view_func=self.index, methods=["GET"])
        self.app.add_url_rule("/register", view_func=self.register, methods=["GET", "POST"])
        self.app.add_url_rule("/login", view_func=self.login, methods=["GET", "POST"])
        self.app.add_url_rule("/logout", view_func=self.logout, methods=["POST"])
        self.app.add_url_rule("/portfolios", view_func=self.portfolios, methods=["GET"])
        self.app.add_url_rule(
            "/portfolios/new", view_func=self.create_portfolio, methods=["GET", "POST"]
        )
        self.app.add_url_rule(
            "/portfolios/<int:portfolio_id>", view_func=self.portfolio_detail, methods=["GET"]
        )
        self.app.add_url_rule(
            "/portfolios/<int:portfolio_id>/buy", view_func=self.buy, methods=["GET", "POST"]
        )
        self.app.add_url_rule(
            "/portfolios/<int:portfolio_id>/sell", view_func=self.sell, methods=["GET", "POST"]
        )
        self.app.add_url_rule("/price", view_func=self.current_price, methods=["GET"])
        self.app.add_url_rule(
            "/portfolios/<int:portfolio_id>/edit",
            view_func=self.edit_portfolio,
            methods=["GET", "POST"],
        )
        self.app.add_url_rule(
            "/portfolios/<int:portfolio_id>/delete",
            view_func=self.delete_portfolio,
            methods=["POST"],
        )

    def current_user(self):
        """Return the logged-in User, or None for a visitor."""
        user_id = session.get("user_id")
        if user_id is None:
            return None
        return self.user_service.get_user(user_id)

    def template_variables(self):
        """Give every template current_user, so base.html can choose the right links."""
        return {"current_user": self.current_user()}

    def index(self):
        """Show the home page."""
        return render_template("index.html")

    def register(self):
        """Show the registration form, or create an account when it is submitted."""
        if request.method == "GET":
            return render_template("register.html")

        username = request.form.get("username", "")
        error = self.user_service.register(
            username,
            request.form.get("password", ""),
            request.form.get("confirm", ""),
        )
        if error:
            return render_template("register.html", error=error, username=username), 400
        return redirect(url_for("login"))

    def login(self):
        """Show the login form, or log the user in when it is submitted."""
        if request.method == "GET":
            return render_template("login.html")

        username = request.form.get("username", "")
        user = self.user_service.login(username, request.form.get("password", ""))
        if user is None:
            # One message for both cases, so it does not reveal which usernames exist.
            error = "Incorrect username or password."
            return render_template("login.html", error=error, username=username), 401

        # Start with an empty session, so nothing is left over from an earlier user.
        session.clear()
        session["user_id"] = user.id
        return redirect(url_for("portfolios"))

    def logout(self):
        """Log the user out and return to the home page."""
        session.clear()
        return redirect(url_for("index"))

    def portfolios(self):
        """Show the logged-in user's portfolios."""
        user = self.current_user()
        if user is None:
            return redirect(url_for("login"))
        portfolios = self.portfolio_service.list_portfolios(user.id)
        return render_template("portfolios.html", portfolios=portfolios)

    def create_portfolio(self):
        """Show the Add portfolio form, or create a portfolio when it is submitted."""
        user = self.current_user()
        if user is None:
            return redirect(url_for("login"))
        if request.method == "GET":
            return render_template(
                "portfolio_create.html", cash=self.portfolio_service.DEFAULT_CASH
            )

        name = request.form.get("name", "")
        cash = request.form.get("cash", "")
        # The owner comes from the session, never from the form, so it cannot be faked.
        error = self.portfolio_service.create_portfolio(user.id, name, cash)
        if error:
            return render_template(
                "portfolio_create.html", error=error, name=name, cash=cash
            ), 400
        return redirect(url_for("portfolios"))

    def portfolio_detail(self, portfolio_id):
        """Show one portfolio: its three amounts, its holdings, and its transaction history."""
        user = self.current_user()
        if user is None:
            return redirect(url_for("login"))
        # Someone else's portfolio gives the same 404 as one that does not exist.
        portfolio = self.portfolio_service.get_portfolio(user.id, portfolio_id)
        if portfolio is None:
            abort(404)
        holdings = self.portfolio_service.get_holdings(portfolio)
        return render_template(
            "portfolio_detail.html",
            portfolio=portfolio,
            summary=self.portfolio_service.get_summary(portfolio, holdings),
            holdings=holdings,
        )

    def buy(self, portfolio_id):
        """Show the Buy form, or buy shares when it is submitted."""
        user = self.current_user()
        if user is None:
            return redirect(url_for("login"))
        # Someone else's portfolio gives the same 404 as one that does not exist.
        portfolio = self.portfolio_service.get_portfolio(user.id, portfolio_id)
        if portfolio is None:
            abort(404)
        symbols = self.portfolio_service.SUGGESTED_SYMBOLS
        if request.method == "GET":
            return render_template("buy.html", portfolio=portfolio, symbols=symbols)

        # Only the symbol and shares are read. A price added to the request by hand is ignored.
        symbol = request.form.get("symbol", "")
        shares = request.form.get("shares", "")
        error = self.portfolio_service.buy_stock(user.id, portfolio_id, symbol, shares)
        if error:
            return render_template(
                "buy.html",
                portfolio=portfolio,
                symbols=symbols,
                error=error,
                symbol=symbol,
                shares=shares,
            ), 400
        return redirect(url_for("portfolio_detail", portfolio_id=portfolio_id))

    def sell(self, portfolio_id):
        """Show the Sell form, or sell shares when it is submitted."""
        user = self.current_user()
        if user is None:
            return redirect(url_for("login"))
        # Someone else's portfolio gives the same 404 as one that does not exist.
        portfolio = self.portfolio_service.get_portfolio(user.id, portfolio_id)
        if portfolio is None:
            abort(404)
        held = self.portfolio_service.count_shares(portfolio)
        if request.method == "GET":
            return render_template("sell.html", portfolio=portfolio, held=held)

        # Only the symbol and shares are read. A price added to the request by hand is ignored.
        symbol = request.form.get("symbol", "")
        shares = request.form.get("shares", "")
        error = self.portfolio_service.sell_stock(user.id, portfolio_id, symbol, shares)
        if error:
            return render_template(
                "sell.html",
                portfolio=portfolio,
                held=held,
                error=error,
                symbol=symbol,
                shares=shares,
            ), 400
        return redirect(url_for("portfolio_detail", portfolio_id=portfolio_id))

    def current_price(self):
        """Return the price of one stock as JSON, for the Get Current Price button."""
        # static/price.js reads the answer, so this sends an error instead of the login page.
        if self.current_user() is None:
            return {"error": "Please log in again."}, 401
        price, error = self.portfolio_service.get_current_price(request.args.get("symbol", ""))
        if error:
            return {"error": error}, 400
        return {"price": format_money(price)}

    def edit_portfolio(self, portfolio_id):
        """Show the edit form, or rename the portfolio when it is submitted."""
        user = self.current_user()
        if user is None:
            return redirect(url_for("login"))
        # Someone else's portfolio gives the same 404 as one that does not exist.
        portfolio = self.portfolio_service.get_portfolio(user.id, portfolio_id)
        if portfolio is None:
            abort(404)
        if request.method == "GET":
            return render_template("portfolio_edit.html", name=portfolio.name)

        # Only the name is read. A cash amount added to the request by hand is ignored.
        name = request.form.get("name", "")
        error = self.portfolio_service.update_portfolio(user.id, portfolio_id, name)
        if error:
            return render_template("portfolio_edit.html", error=error, name=name), 400
        return redirect(url_for("portfolios"))

    def delete_portfolio(self, portfolio_id):
        """Delete one portfolio permanently and return to the list."""
        user = self.current_user()
        if user is None:
            return redirect(url_for("login"))
        # Someone else's portfolio gives the same 404 as one that does not exist.
        if not self.portfolio_service.delete_portfolio(user.id, portfolio_id):
            abort(404)
        return redirect(url_for("portfolios"))


if __name__ == "__main__":
    load_dotenv()
    PortfolioServer(load_secret_key()).app.run(debug=True)
