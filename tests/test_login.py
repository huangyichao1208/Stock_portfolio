import pytest


def test_login_page_shows_form(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert b'name="username"' in response.data
    assert b'name="password"' in response.data


def test_logout_rejects_get(client):
    assert client.get("/logout").status_code == 405


# One test for each FR02 acceptance criterion.
# Remove the skip marker and replace pass when the code behind it is written.


@pytest.mark.skip(reason="TODO FR02")
def test_correct_login_redirects_to_portfolios(client):
    pass


@pytest.mark.skip(reason="TODO FR02")
def test_wrong_username_and_wrong_password_show_same_error(client):
    pass


@pytest.mark.skip(reason="TODO FR02")
def test_portfolios_redirects_visitor_to_login(client):
    pass


@pytest.mark.skip(reason="TODO FR02")
def test_portfolios_is_closed_after_logout(client):
    pass
