import pytest

from main import PortfolioServer


@pytest.fixture
def app():
    """Create an app with an empty in-memory database, so tests never touch portfolio.db."""
    server = PortfolioServer(secret_key="test-key", database_uri="sqlite:///:memory:")
    server.app.config["TESTING"] = True
    # Most tests post forms directly, without the hidden token. test_csrf.py covers the protection.
    server.app.config["WTF_CSRF_ENABLED"] = False
    return server.app


@pytest.fixture
def client(app):
    return app.test_client()


def log_in_as(app, username):
    """Register a user and return a client that is logged in as them."""
    client = app.test_client()
    client.post(
        "/register",
        data={"username": username, "password": "secret", "confirm": "secret"},
    )
    client.post("/login", data={"username": username, "password": "secret"})
    return client


@pytest.fixture
def alice(app):
    return log_in_as(app, "alice")


@pytest.fixture
def bob(app):
    return log_in_as(app, "bob")
