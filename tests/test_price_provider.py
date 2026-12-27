from decimal import Decimal
from types import SimpleNamespace

import pandas as pd
import pytest
import requests
import yfinance as yf

import price_provider
from price_provider import (
    FinnhubProvider,
    NotUSStock,
    PriceProvider,
    PriceUnavailable,
    SourceDown,
    SymbolNotFound,
    YahooProvider,
)


class FakeSource:
    """A price source that returns a price or raises an error, and counts the questions."""

    def __init__(self, answer):
        self.answer = answer
        self.calls = 0

    def get_price(self, symbol):
        self.calls += 1
        if isinstance(self.answer, Exception):
            raise self.answer
        return Decimal(self.answer)


@pytest.fixture
def clock(monkeypatch):
    """A clock that tests can move forward without waiting."""
    clock = SimpleNamespace(now=1000.0)
    monkeypatch.setattr(price_provider.time, "monotonic", lambda: clock.now)
    return clock


@pytest.fixture
def finnhub(monkeypatch):
    """Return a function that sets Finnhub's answer. It returns the list of requests sent."""

    def answer(status=200, body=None, error=None):
        sent = []

        def fake_get(url, **options):
            sent.append((url, options))
            if error:
                raise error
            response = requests.Response()
            response.status_code = status
            response._content = body
            return response

        monkeypatch.setattr(price_provider.requests, "get", fake_get)
        return sent

    return answer


@pytest.fixture
def yahoo(monkeypatch):
    """Return a function that sets Yahoo's answer. It returns the list of symbols asked."""

    def answer(closes=(), currency="USD", error=None):
        asked = []

        class FakeTicker:
            history_metadata = {"currency": currency}

            def __init__(self, symbol):
                asked.append(symbol)

            def history(self, **options):
                if error:
                    raise error
                return pd.DataFrame({"Close": list(closes)}, dtype=float)

        monkeypatch.setattr(yf, "Ticker", FakeTicker)
        return asked

    return answer


def test_finnhub_price_and_key_in_header(finnhub):
    sent = finnhub(body=b'{"c": 345.67}')

    assert FinnhubProvider("my-key").get_price("AAPL") == Decimal("345.67")
    [(url, options)] = sent
    assert "my-key" not in url and "my-key" not in str(options["params"])
    assert options["headers"] == {"X-Finnhub-Token": "my-key"}
    assert options["timeout"] == price_provider.TIMEOUT


def test_finnhub_zero_means_not_found(finnhub):
    finnhub(body=b'{"c": 0}')

    with pytest.raises(SymbolNotFound, match='Stock symbol "ABCD" was not found.'):
        FinnhubProvider("my-key").get_price("ABCD")


@pytest.mark.parametrize(
    "answer",
    [
        {"status": 401},
        {"status": 429},
        {"status": 500},
        {"body": b"not json"},
        {"body": b"{}"},
        {"error": requests.Timeout("my-key")},
    ],
)
def test_finnhub_failure_is_not_a_missing_stock(finnhub, caplog, answer):
    finnhub(**answer)

    with pytest.raises(SourceDown) as raised:
        FinnhubProvider("my-key").get_price("AAPL")

    assert "my-key" not in str(raised.value)
    assert "Finnhub" in caplog.text and "my-key" not in caplog.text


def test_finnhub_stock_outside_the_plan_does_not_mean_finnhub_is_down(finnhub):
    finnhub(status=403)

    with pytest.raises(PriceUnavailable) as raised:
        FinnhubProvider("my-key").get_price("SHOP.TO")

    assert not isinstance(raised.value, SourceDown)


def test_yahoo_uses_the_latest_price_with_four_decimals(yahoo):
    yahoo(closes=[340.0, 345.6700134277344, float("nan")])

    assert str(YahooProvider().get_price("AAPL")) == "345.6700"


def test_yahoo_share_class_is_written_with_a_dash(yahoo):
    asked = yahoo(closes=[587.84])

    YahooProvider().get_price("BRK.B")
    YahooProvider().get_price("AAPL")

    assert asked == ["BRK-B", "AAPL"]


@pytest.mark.parametrize(
    "answer",
    [{}, {"error": yf.exceptions.YFPricesMissingError("ABCD", "")}],
)
def test_no_data_from_yahoo_does_not_prove_that_a_stock_is_missing(yahoo, answer):
    yahoo(**answer)

    with pytest.raises(PriceUnavailable) as raised:
        YahooProvider().get_price("ABCD")

    assert not isinstance(raised.value, SourceDown)


def test_yahoo_network_error_means_yahoo_is_down(yahoo):
    yahoo(error=ConnectionError())

    with pytest.raises(SourceDown):
        YahooProvider().get_price("AAPL")


def test_price_in_another_currency_is_rejected(yahoo):
    yahoo(closes=[257.88], currency="CAD")

    # Finnhub's answer does not matter, because the currency settles it.
    for finnhub_error in (SymbolNotFound("XYZ"), PriceUnavailable()):
        with pytest.raises(NotUSStock, match='Only US stocks are supported, and "XYZ"'):
            PriceProvider([FakeSource(finnhub_error), YahooProvider()]).get_price("XYZ")


def test_yahoo_is_asked_only_when_finnhub_has_no_price():
    second = FakeSource("20")

    assert PriceProvider([FakeSource("10"), second]).get_price("AAPL") == Decimal("10")
    assert second.calls == 0
    for error in (SymbolNotFound("AAPL"), PriceUnavailable(), SourceDown()):
        assert PriceProvider([FakeSource(error), second]).get_price("AAPL") == Decimal("20")


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        (SymbolNotFound("ABCD"), PriceUnavailable(), SymbolNotFound),
        (SourceDown(), PriceUnavailable(), PriceUnavailable),
        (SourceDown(), SourceDown(), PriceUnavailable),
    ],
)
def test_error_when_no_source_has_a_price(first, second, expected):
    provider = PriceProvider([FakeSource(first), FakeSource(second)])

    with pytest.raises(expected):
        provider.get_price("ABCD")


def test_price_is_remembered_for_60_seconds(clock):
    source = FakeSource("10")
    provider = PriceProvider([source])
    provider.get_price("AAPL")
    source.answer = "11"

    clock.now += 59
    assert provider.get_price("AAPL") == Decimal("10")
    clock.now += 1
    assert provider.get_price("AAPL") == Decimal("11")
    assert source.calls == 2


def test_source_that_is_down_is_skipped_for_a_while(clock):
    first, second = FakeSource(SourceDown()), FakeSource("20")
    provider = PriceProvider([first, second])

    provider.get_price("AAPL")
    provider.get_price("MSFT")
    assert first.calls == 1
    clock.now += PriceProvider.PAUSE_SECONDS
    provider.get_price("TSLA")
    assert first.calls == 2


@pytest.mark.parametrize(
    ("key", "expected"),
    [("my-key", [FinnhubProvider, YahooProvider]), (" ", [YahooProvider]), (None, [YahooProvider])],
)
def test_finnhub_is_used_only_with_a_key(monkeypatch, key, expected):
    monkeypatch.delenv("FINNHUB_API_KEY", raising=False)
    if key is not None:
        monkeypatch.setenv("FINNHUB_API_KEY", key)

    assert [type(source) for source in PriceProvider().sources] == expected
