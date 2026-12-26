import pytest


@pytest.fixture
def account(client):
    """Register an account that the tests can log in to."""
    client.post(
        "/register",
        data={"username": "alice", "password": "secret", "confirm": "secret"},
    )


def login(client, username="alice", password="secret"):
    """Submit the login form."""
    return client.post("/login", data={"username": username, "password": password})


def test_login_page_shows_form(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert b'name="username"' in response.data
    assert b'name="password"' in response.data


@pytest.mark.parametrize("username", ["alice", " alice "])
def test_correct_login_redirects_to_portfolios(client, account, username):
    response = login(client, username=username)

    assert response.status_code == 302
    assert response.location == "/portfolios"
    assert client.get("/portfolios").status_code == 200


def test_wrong_username_and_wrong_password_show_same_error(client, account):
    wrong_username = login(client, username="bob")
    wrong_password = login(client, password="wrong")

    for response in (wrong_username, wrong_password):
        assert response.status_code == 401
        assert b"Incorrect username or password." in response.data
    assert client.get("/portfolios").status_code == 302


def test_portfolios_redirects_visitor_to_login(client):
    response = client.get("/portfolios")

    assert response.status_code == 302
    assert response.location == "/login"


def test_portfolios_is_closed_after_logout(client, account):
    login(client)

    response = client.post("/logout")

    assert response.status_code == 302
    assert response.location == "/"
    assert client.get("/portfolios").location == "/login"


def test_logout_rejects_get(client, account):
    login(client)

    assert client.get("/logout").status_code == 405
    assert client.get("/portfolios").status_code == 200


def test_session_of_missing_user_is_treated_as_visitor(client):
    with client.session_transaction() as session:
        session["user_id"] = 999

    assert client.get("/portfolios").location == "/login"


def test_header_links_depend_on_login(client, account):
    visitor_page = client.get("/").data
    login(client)
    user_page = client.get("/").data

    assert b"Log in" in visitor_page and b"Log out" not in visitor_page
    assert b"Log out" in user_page and b"Log in" not in user_page
