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
        ("GET", "/portfolios/1/buy"),
        ("GET", "/portfolios/1/sell"),
        ("GET", "/portfolios/1/edit"),
        ("POST", "/portfolios/1/edit"),
        ("POST", "/portfolios/1/delete"),
    ],
)
def test_visitor_is_redirected_to_login(client, method, url):
    response = client.open(url, method=method)

    assert response.status_code == 302
    assert response.location == "/login"


def test_edit_form_shows_current_name_and_no_cash_field(alice):
    add_portfolio(alice)

    response = alice.get("/portfolios/1/edit")

    assert response.status_code == 200
    assert b'value="Retirement"' in response.data
    assert b'name="cash"' not in response.data


def test_rename_changes_the_name(app, alice):
    add_portfolio(alice)

    response = alice.post("/portfolios/1/edit", data={"name": " Travel "})

    assert response.status_code == 302
    assert response.location == "/portfolios"
    assert get_portfolios(app)[0].name == "Travel"


def test_edit_ignores_every_field_except_the_name(app, alice, bob):
    add_portfolio(alice)

    # The form has no such fields, but anyone can add them to a request by hand.
    alice.post("/portfolios/1/edit", data={"name": "Travel", "cash": "999999", "user_id": "2"})

    portfolio = get_portfolios(app)[0]
    assert portfolio.name == "Travel"
    assert portfolio.cash == Decimal("2500.50")
    assert portfolio.user_id == 1


@pytest.mark.parametrize("name", ["Retirement", "RETIREMENT"])
def test_portfolio_can_keep_its_own_name(app, alice, name):
    add_portfolio(alice)

    response = alice.post("/portfolios/1/edit", data={"name": name})

    assert response.status_code == 302
    assert get_portfolios(app)[0].name == name


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("", b"Please enter a portfolio name."),
        ("   ", b"Please enter a portfolio name."),
        (" savings ", b"You already have a portfolio with this name."),
    ],
)
def test_invalid_new_name_shows_error(app, alice, name, message):
    add_portfolio(alice)
    add_portfolio(alice, name="Savings")

    response = alice.post("/portfolios/1/edit", data={"name": name})

    assert response.status_code == 400
    assert message in response.data
    assert [p.name for p in get_portfolios(app)] == ["Retirement", "Savings"]


def test_delete_removes_only_that_portfolio(app, alice):
    add_portfolio(alice)
    add_portfolio(alice, name="Savings")

    response = alice.post("/portfolios/1/delete")

    assert response.status_code == 302
    assert response.location == "/portfolios"
    assert [p.name for p in get_portfolios(app)] == ["Savings"]


def test_delete_button_asks_for_confirmation(alice):
    add_portfolio(alice)

    assert b"return confirm(" in alice.get("/portfolios").data


def test_opening_the_delete_url_does_not_delete(app, alice):
    add_portfolio(alice)

    assert alice.get("/portfolios/1/delete").status_code == 405
    assert len(get_portfolios(app)) == 1


@pytest.mark.parametrize(
    ("method", "action"),
    [
        ("GET", ""),
        ("GET", "/buy"),
        ("GET", "/sell"),
        ("GET", "/edit"),
        ("POST", "/edit"),
        ("POST", "/delete"),
    ],
)
def test_other_users_portfolio_looks_like_a_missing_one(app, alice, bob, method, action):
    add_portfolio(alice)

    someone_elses = bob.open(f"/portfolios/1{action}", method=method, data={"name": "Mine"})
    missing = bob.open(f"/portfolios/999{action}", method=method, data={"name": "Mine"})

    assert someone_elses.status_code == missing.status_code == 404
    assert someone_elses.data == missing.data
    assert [p.name for p in get_portfolios(app)] == ["Retirement"]


def test_detail_page_shows_name_and_three_amounts(alice):
    add_portfolio(alice)

    response = alice.get("/portfolios/1")
    # Join the lines, so each label can be checked together with its own amount.
    page = "".join(line.strip() for line in response.get_data(as_text=True).splitlines())

    assert response.status_code == 200
    assert '<h1 class="portfolio-name">Retirement</h1>' in page
    assert "<h2>Stock Capital</h2><p>$0.00</p>" in page
    assert "<h2>Remaining Cash</h2><p>$2,500.50</p>" in page
    assert "<h2>Profit/Loss</h2><p>$0.00</p>" in page


def test_detail_page_shows_empty_holdings_and_history(alice):
    add_portfolio(alice)

    page = alice.get("/portfolios/1").data

    assert b"No holdings yet." in page
    assert b"No transactions yet." in page


@pytest.mark.parametrize("action", ["buy", "sell"])
def test_buy_and_sell_open_a_placeholder(alice, action):
    # TODO FR05: replace this test when buying and selling work.
    add_portfolio(alice)

    assert f'href="/portfolios/1/{action}"'.encode() in alice.get("/portfolios/1").data
    response = alice.get(f"/portfolios/1/{action}")

    assert response.status_code == 200
    assert b"Retirement" in response.data
    assert b"This page is not available yet." in response.data
