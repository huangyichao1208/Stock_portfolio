from flask import Flask, render_template


class Invest7Server:
    """Create the Flask app and connect each URL to a method."""

    def __init__(self):
        # TODO: Load SECRET_KEY from an environment variable when adding login and forms.
        self.app = Flask(__name__)
        self.register_routes()

    def register_routes(self):
        """List every URL in one place."""
        self.app.add_url_rule("/", view_func=self.index, methods=["GET"])

    def index(self):
        """Show the home page."""
        return render_template("index.html")


if __name__ == "__main__":
    Invest7Server().app.run(debug=True)
