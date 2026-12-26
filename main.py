import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, request, session, url_for
from flask_wtf import CSRFProtect

from database import db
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
        self.app.context_processor(self.template_variables)
        self.register_routes()

    def register_routes(self):
        """List every URL in one place."""
        self.app.add_url_rule("/", view_func=self.index, methods=["GET"])
        self.app.add_url_rule("/register", view_func=self.register, methods=["GET", "POST"])
        self.app.add_url_rule("/login", view_func=self.login, methods=["GET", "POST"])
        self.app.add_url_rule("/logout", view_func=self.logout, methods=["POST"])
        self.app.add_url_rule("/portfolios", view_func=self.portfolios, methods=["GET"])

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
        """Show the portfolio list. Only logged-in users may open this page."""
        if self.current_user() is None:
            return redirect(url_for("login"))
        return render_template("portfolios.html")


if __name__ == "__main__":
    load_dotenv()
    PortfolioServer(load_secret_key()).app.run(debug=True)
