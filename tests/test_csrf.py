import re

import pytest

from main import PortfolioServer


@pytest.fixture
def client():
    """Create a client for an app with CSRF protection on, as on the real site."""
    server = PortfolioServer(secret_key="test-key", database_uri="sqlite:///:memory:")
    return server.app.test_client()


def post_form(client, page, action, **fields):
    """Open a page, then submit its form with the hidden token, like a browser does."""
    html = client.get(page).get_data(as_text=True)
    token = re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)
    return client.post(action, data={"csrf_token": token, **fields})


@pytest.mark.parametrize(
    "url",
    [
        "/register",
        "/login",
        "/logout",
        "/portfolios/new",
        "/portfolios/1/buy",
        "/portfolios/1/sell",
        "/portfolios/1/edit",
        "/portfolios/1/delete",
    ],
)
def test_post_without_token_is_rejected(client, url):
    assert client.post(url).status_code == 400


def test_forms_with_token_are_accepted(client):
    registered = post_form(
        client, "/register", "/register", username="alice", password="secret", confirm="secret"
    )
    logged_in = post_form(client, "/login", "/login", username="alice", password="secret")
    added = post_form(client, "/portfolios/new", "/portfolios/new", name="Savings")
    bought = post_form(
        client, "/portfolios/1/buy", "/portfolios/1/buy", symbol="AAPL", shares="2"
    )
    sold = post_form(
        client, "/portfolios/1/sell", "/portfolios/1/sell", symbol="AAPL", shares="1"
    )
    edited = post_form(client, "/portfolios/1/edit", "/portfolios/1/edit", name="Travel")
    deleted = post_form(client, "/portfolios", "/portfolios/1/delete")
    logged_out = post_form(client, "/portfolios", "/logout")

    assert registered.location == "/login"
    assert logged_in.location == "/portfolios"
    assert added.location == "/portfolios"
    assert bought.location == "/portfolios/1"
    assert sold.location == "/portfolios/1"
    assert edited.location == "/portfolios"
    assert deleted.location == "/portfolios"
    assert logged_out.location == "/"
    assert client.get("/portfolios").location == "/login"
