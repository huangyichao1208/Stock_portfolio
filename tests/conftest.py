import pytest

from main import Invest7Server


@pytest.fixture
def client():
    server = Invest7Server()
    server.app.config["TESTING"] = True
    return server.app.test_client()
