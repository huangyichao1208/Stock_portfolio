import pytest

from user import User


def register(client, username="alice", password="secret", confirm="secret"):
    """Submit the registration form."""
    return client.post(
        "/register",
        data={"username": username, "password": password, "confirm": confirm},
    )


def get_users(app):
    """Return every user in the test database."""
    with app.app_context():
        return User.query.all()


def test_register_page_shows_form(client):
    response = client.get("/register")

    assert response.status_code == 200
    assert b"Create an account" in response.data


def test_valid_registration_creates_account_and_redirects_to_login(app, client):
    response = register(client)

    assert response.status_code == 302
    assert response.location == "/login"
    assert client.get("/login").status_code == 200
    assert [user.username for user in get_users(app)] == ["alice"]


@pytest.mark.parametrize("username", ["alice", " alice "])
def test_taken_username_shows_error(app, client, username):
    register(client)

    response = register(client, username=username, password="other", confirm="other")

    assert b"This username is already taken." in response.data
    users = get_users(app)
    assert len(users) == 1
    assert users[0].check_password("secret")


def test_different_passwords_show_error(app, client):
    response = register(client, confirm="different")

    assert b"Passwords do not match." in response.data
    assert get_users(app) == []


@pytest.mark.parametrize(
    "empty_field",
    [{"username": ""}, {"username": "   "}, {"password": ""}, {"confirm": ""}],
)
def test_empty_field_shows_error(app, client, empty_field):
    response = register(client, **empty_field)

    assert b"Please fill in every field." in response.data
    assert get_users(app) == []


def test_password_with_3_characters_shows_error(app, client):
    response = register(client, password="abc", confirm="abc")

    assert b"Password must be at least 4 characters." in response.data
    assert get_users(app) == []


def test_password_with_4_characters_is_accepted(app, client):
    register(client, password="abcd", confirm="abcd")

    assert len(get_users(app)) == 1


def test_password_is_stored_only_as_hash(app, client):
    register(client, password="secret", confirm="secret")

    user = get_users(app)[0]
    assert "secret" not in user.password_hash
    assert user.check_password("secret")
    assert not user.check_password("wrong")
