import pytest

from main import load_secret_key


def test_secret_key_is_read_from_environment(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "key-from-environment")

    assert load_secret_key() == "key-from-environment"


def test_missing_secret_key_stops_with_clear_error(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)

    with pytest.raises(SystemExit, match="SECRET_KEY is not set"):
        load_secret_key()


def test_empty_secret_key_stops_with_clear_error(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "")

    with pytest.raises(SystemExit, match="SECRET_KEY is not set"):
        load_secret_key()
