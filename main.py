import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, request, session, url_for
from flask_wtf import CSRFProtect

from database import db
from portfolio_service import PortfolioService
from user_service import UserService

# An absolute path, so the site uses the same file wherever it is started from.
DATABASE_PATH = Path(__file__).resolve().parent / "portfolio.db"


def load_secret_key():
    """Return SECRET_KEY from the environment, or stop with a clear message."""
    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        raise SystemExit("SECRET_KEY is not set. Add it to your .env file (see .env.example).")
    return secret_key


class PortfolioServer:
    """Create the Flask app and connect each URL to a method."""

    def __init__(self, secret_key, database_uri=f"sqlite:///{DATABASE_PATH}"):
        self.app = Flask(__name__)
        self.app.config["SECRET_KEY"] = secret_key
        self.app.config["SQLALCHEMY_DATABASE_URI"] = database_uri
        db.init_app(self.app)
        with self.app.app_context():
            db.create_all()

        # Reject every POST that does not carry the hidden token from one of our own forms.
        CSRFProtect(self.app)

        self.user_service = UserService()
        self.portfolio_service = PortfolioService()
        self.app.context_processor(self.template_variables)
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
        # TODO FR03: add "POST" when edit_portfolio() handles the submitted form.
        self.app.add_url_rule(
            "/portfolios/<int:portfolio_id>/edit", view_func=self.edit_portfolio, methods=["GET"]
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
        """Show one portfolio. For now, a placeholder that shows no portfolio data."""
        if self.current_user() is None:
            return redirect(url_for("login"))
        # TODO FR03: call portfolio_service.get_portfolio(user.id, portfolio_id). If it returns
        # None, call abort(404), so nobody can open someone else's portfolio (IDOR).
        # Otherwise pass the portfolio to the template.
        return render_template("portfolio_detail.html")

    def edit_portfolio(self, portfolio_id):
        """Show the edit form. For now, a placeholder that shows no portfolio data."""
        if self.current_user() is None:
            return redirect(url_for("login"))
        # TODO FR03: check the owner as in portfolio_detail(), for both GET and POST.
        # GET shows the form with the current values. POST calls update_portfolio().
        return render_template("portfolio_edit.html")

    def delete_portfolio(self, portfolio_id):
        """Delete one portfolio. For now, only return to the list without deleting."""
        if self.current_user() is None:
            return redirect(url_for("login"))
        # TODO FR03: call portfolio_service.delete_portfolio(user.id, portfolio_id), and
        # abort(404) if it returns False, so nobody can delete someone else's portfolio (IDOR).
        # Then remove "disabled" from the Delete button in portfolios.html.
        return redirect(url_for("portfolios"))


if __name__ == "__main__":
    load_dotenv()
    PortfolioServer(load_secret_key()).app.run(debug=True)
