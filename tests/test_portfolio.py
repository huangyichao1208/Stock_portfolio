from decimal import Decimal

import pytest

from portfolio import Portfolio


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


def add_portfolio(client, name="Retirement", cash="2500.50", **extra):
    """Submit the Add portfolio form."""
    return client.post("/portfolios/new", data={"name": name, "cash": cash, **extra})


def get_portfolios(app):
    """Return every portfolio in the test database."""
    with app.app_context():
        return Portfolio.query.all()


def test_new_user_sees_empty_list(alice):
    response = alice.get("/portfolios")

    assert response.status_code == 200
    assert b"You have no portfolios yet." in response.data


def test_form_is_filled_in_with_default_cash(alice):
    response = alice.get("/portfolios/new")

    assert response.status_code == 200
    assert b'value="10000.00"' in response.data


def test_added_portfolio_appears_in_list(app, alice):
    response = add_portfolio(alice)

    assert response.status_code == 302
    assert response.location == "/portfolios"
    page = alice.get("/portfolios").data
    assert b"Retirement" in page
    assert b"$2,500.50" in page
    assert get_portfolios(app)[0].cash == Decimal("2500.50")


def test_empty_cash_uses_default(app, alice):
    add_portfolio(alice, cash="")

    assert get_portfolios(app)[0].cash == Decimal("10000.00")


@pytest.mark.parametrize("cash", ["0", "1000000000"])
def test_smallest_and_largest_cash_are_accepted(app, alice, cash):
    add_portfolio(alice, cash=cash)

    assert get_portfolios(app)[0].cash == Decimal(cash)


@pytest.mark.parametrize("name", ["", "   "])
def test_empty_name_shows_error(app, alice, name):
    response = add_portfolio(alice, name=name)

    assert response.status_code == 400
    assert b"Please enter a portfolio name." in response.data
    assert get_portfolios(app) == []


@pytest.mark.parametrize(
    ("cash", "message"),
    [
        ("abc", b"must be a number"),
        ("NaN", b"must be a number"),
        ("Infinity", b"must be a number"),
        ("-1", b"cannot be negative"),
        ("1000000000.01", b"cannot be more than $1,000,000,000.00"),
        ("1e999999", b"cannot be more than"),
    ],
)
def test_invalid_cash_shows_error(app, alice, cash, message):
    response = add_portfolio(alice, cash=cash)

    assert response.status_code == 400
    assert message in response.data
    # The form keeps what the user typed.
    assert b'value="Retirement"' in response.data
    assert get_portfolios(app) == []


@pytest.mark.parametrize("name", ["Retirement", " retirement "])
def test_own_duplicate_name_shows_error(app, alice, name):
    add_portfolio(alice)

    response = add_portfolio(alice, name=name)

    assert response.status_code == 400
    assert b"You already have a portfolio with this name." in response.data
    assert len(get_portfolios(app)) == 1


def test_two_users_can_use_the_same_name(app, alice, bob):
    add_portfolio(alice)
    add_portfolio(bob)

    assert len(get_portfolios(app)) == 2


def test_list_shows_only_own_portfolios(alice, bob):
    add_portfolio(alice, name="Alice savings")
    add_portfolio(bob, name="Bob savings")

    alice_page = alice.get("/portfolios").data
    bob_page = bob.get("/portfolios").data

    assert b"Alice savings" in alice_page and b"Bob savings" not in alice_page
    assert b"Bob savings" in bob_page and b"Alice savings" not in bob_page


def test_owner_cannot_be_chosen_in_the_form(alice, bob):
    # Alice is user 1 and Bob is user 2.
    add_portfolio(alice, name="Alice savings", user_id="2")

    assert b"Alice savings" in alice.get("/portfolios").data
    assert b"Alice savings" not in bob.get("/portfolios").data


@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("GET", "/portfolios/new"),
        ("POST", "/portfolios/new"),
        ("GET", "/portfolios/1"),
        ("GET", "/portfolios/1/edit"),
        ("POST", "/portfolios/1/delete"),
    ],
)
def test_visitor_is_redirected_to_login(client, method, url):
    response = client.open(url, method=method)

    assert response.status_code == 302
    assert response.location == "/login"


# The pages below are placeholders. Until they are finished, they must not fail or
# reveal or change anything. TODO FR03: replace these tests as each page is implemented,
# and check that Bob gets a 404 for Alice's portfolio.


@pytest.mark.parametrize("url", ["/portfolios/1", "/portfolios/1/edit"])
def test_placeholder_pages_reveal_nothing(alice, bob, url):
    add_portfolio(alice, name="Alice savings")

    response = bob.get(url)

    assert response.status_code == 200
    assert b"This page is not available yet." in response.data
    assert b"Alice savings" not in response.data


def test_placeholder_delete_changes_nothing(app, alice, bob):
    add_portfolio(alice)

    for client in (alice, bob):
        assert client.post("/portfolios/1/delete").location == "/portfolios"
    assert len(get_portfolios(app)) == 1
