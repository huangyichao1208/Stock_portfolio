import pytest

from main import PortfolioServer


@pytest.fixture
def app():
    """Create an app with an empty in-memory database, so tests never touch portfolio.db."""
    server = PortfolioServer(secret_key="test-key", database_uri="sqlite:///:memory:")
    server.app.config["TESTING"] = True
    return server.app


@pytest.fixture
def client(app):
    return app.test_client()
