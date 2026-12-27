from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from html import unescape

import pytest

from conftest import FakePriceProvider, log_in_as
from main import PortfolioServer
from portfolio import Portfolio
from price_provider import NotUSStock, PriceUnavailable, SymbolNotFound
from transaction import Transaction


@pytest.fixture
def trader(alice):
    """Alice, with portfolio 1 holding $1,000.00 in cash."""
    alice.post("/portfolios/new", data={"name": "Retirement", "cash": "1000"})
    return alice


@pytest.fixture
def set_price(prices):
    """Return a function that changes the price of every stock."""

    def change(price):
        prices.price = Decimal(price)

    return change


def trade(client, action, symbol="AAPL", shares="2", **extra):
    """Submit the Buy or Sell form of portfolio 1."""
    return client.post(
        f"/portfolios/1/{action}", data={"symbol": symbol, "shares": shares, **extra}
    )


def get_cash(app):
    with app.app_context():
        return Portfolio.query.first().cash


def get_transactions(app):
    with app.app_context():
        return Transaction.query.order_by(Transaction.id).all()


def detail_page(client):
    """Return the detail page on one line, so each label can be checked with its amount."""
    html = client.get("/portfolios/1").get_data(as_text=True)
    return "".join(line.strip() for line in html.splitlines())


def test_refresh_button_reloads_the_page_with_the_latest_price(trader, set_price):
    trade(trader, "buy", shares="2")
    assert '<a class="button" href="/portfolios/1">Refresh</a>' in detail_page(trader)

    set_price("200.00")

    assert "<td>$200.00</td><td>$400.00</td>" in detail_page(trader)


def test_buy_form_suggests_seven_symbols_in_a_text_field(trader):
    page = trader.get("/portfolios/1/buy").get_data(as_text=True)

    assert '<input id="symbol" name="symbol" list="symbol-suggestions"' in page
    for symbol in ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA"]:
        assert f'<option value="{symbol}"' in page
    assert page.count("<option") == 7
    assert 'name="price"' not in page


def test_sell_form_suggests_only_the_stocks_held(trader):
    trade(trader, "buy", symbol="IBM", shares="3")

    page = trader.get("/portfolios/1/sell").get_data(as_text=True)

    assert '<option value="IBM">3 held</option>' in page
    assert page.count("<option") == 1
    assert 'name="price"' not in page


@pytest.mark.parametrize("symbol", ["shop.to", "VOD.L", "SONY.T", "BMW.DE"])
def test_stock_from_a_foreign_exchange_is_rejected(app, trader, symbol):
    message = f'Only US stocks are supported, and "{symbol.upper()}" is not one.'

    # The fake price provider has a price for it, so this is the check of the symbol itself.
    response = trade(trader, "buy", symbol=symbol)

    assert response.status_code == 400
    assert message in unescape(response.get_data(as_text=True))
    assert trader.get(f"/price?symbol={symbol}").json == {"error": message}
    assert get_transactions(app) == []


def test_share_class_with_a_dash_is_the_same_stock(app, trader):
    trade(trader, "buy", symbol="BRK.B", shares="1")
    trade(trader, "buy", symbol="brk-b", shares="1")

    assert [t.symbol for t in get_transactions(app)] == ["BRK.B"] * 2


def test_other_symbols_can_be_typed_in_any_case(app, trader):
    trade(trader, "buy", symbol=" brk.b ", shares="2")
    trade(trader, "buy", symbol="BRK.B", shares="1")
    response = trade(trader, "sell", symbol="Brk.b", shares="3")

    assert response.status_code == 302
    assert [t.symbol for t in get_transactions(app)] == ["BRK.B"] * 3
    assert get_cash(app) == Decimal("1000.00")


@pytest.mark.parametrize("action", ["buy", "sell"])
def test_forms_have_a_price_button_and_a_read_only_price(trader, action):
    page = trader.get(f"/portfolios/1/{action}").get_data(as_text=True)

    assert 'data-url="/price">Get Current Price</button>' in page
    assert '<input id="price" placeholder="$0.00" autocomplete="off" readonly>' in page


def test_price_comes_from_the_price_provider(trader, set_price):
    assert trader.get("/price?symbol=AAPL").json == {"price": "$175.00"}

    set_price("1234.5")

    assert trader.get("/price?symbol= ibm ").json == {"price": "$1,234.50"}


@pytest.mark.parametrize("query", ["", "?symbol=", "?symbol=AA PL", "?symbol=<b>"])
def test_price_of_an_invalid_symbol_is_an_error(trader, query):
    response = trader.get(f"/price{query}")

    assert response.status_code == 400
    assert response.json == {"error": "Please enter a stock symbol, such as AAPL."}


def test_visitor_cannot_look_up_a_price(client):
    response = client.get("/price?symbol=AAPL")

    assert response.status_code == 401
    assert "price" not in response.json


@pytest.mark.parametrize(
    ("price_error", "message"),
    [
        (SymbolNotFound("ABCD"), 'Stock symbol "ABCD" was not found.'),
        (NotUSStock("ABCD"), 'Only US stocks are supported, and "ABCD" is not one.'),
        (PriceUnavailable(), "Price is unavailable right now. Try again later."),
    ],
)
def test_without_a_price_there_is_no_trade(app, trader, prices, price_error, message):
    trade(trader, "buy", symbol="ABCD")
    prices.errors["ABCD"] = price_error

    button = trader.get("/price?symbol=abcd")
    trades = [trade(trader, action, symbol="abcd") for action in ("buy", "sell")]

    assert button.status_code == 400
    assert button.json == {"error": message}
    for response in trades:
        assert response.status_code == 400
        assert message in unescape(response.get_data(as_text=True))
        # The form keeps what the user typed.
        assert b'value="abcd" placeholder' in response.data
    assert get_cash(app) == Decimal("650.00")
    assert len(get_transactions(app)) == 1


def test_detail_page_shows_a_dash_for_a_missing_price(trader, prices):
    trade(trader, "buy", symbol="AAPL", shares="1")
    trade(trader, "buy", symbol="MSFT", shares="1")
    notice = "Some prices are unavailable right now"
    assert notice not in detail_page(trader)
    prices.errors["MSFT"] = PriceUnavailable()

    page = detail_page(trader)

    assert notice in page
    assert "<td>MSFT</td><td>1</td><td>$175.00</td><td>—</td><td>—</td><td>—</td>" in page
    assert "<td>AAPL</td><td>1</td><td>$175.00</td><td>$175.00</td>" in page
    # A total without MSFT would be wrong, but the cash is still known.
    assert "<h2>Stock Capital</h2><p>—</p>" in page
    assert "<h2>Remaining Cash</h2><p>$650.00</p>" in page
    assert "<h2>Profit/Loss</h2><p>—</p>" in page


def test_buy_reduces_cash_and_saves_the_transaction(app, trader):
    response = trade(trader, "buy")

    assert response.status_code == 302
    assert response.location == "/portfolios/1"
    assert get_cash(app) == Decimal("650.00")
    [saved] = get_transactions(app)
    assert (saved.symbol, saved.type, saved.shares) == ("AAPL", "BUY", 2)
    assert (saved.price, saved.cost) == (Decimal("175.00"), Decimal("350.00"))
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    assert now - timedelta(minutes=1) < saved.created_at <= now


def test_sell_increases_cash_and_saves_the_transaction(app, trader):
    trade(trader, "buy", shares="3")

    response = trade(trader, "sell", shares="1")

    assert response.status_code == 302
    assert response.location == "/portfolios/1"
    assert get_cash(app) == Decimal("650.00")
    saved = get_transactions(app)[1]
    assert (saved.type, saved.shares, saved.cost) == ("SELL", 1, Decimal("175.00"))


def test_price_in_the_request_is_ignored(app, trader):
    trade(trader, "buy", price="0.01")
    trade(trader, "sell", price="9999")

    assert [t.price for t in get_transactions(app)] == [Decimal("175.00")] * 2
    assert get_cash(app) == Decimal("1000.00")


def test_can_spend_all_cash_but_not_more(app, alice):
    alice.post("/portfolios/new", data={"name": "Small", "cash": "350"})

    too_many = trade(alice, "buy", shares="3")
    exact = trade(alice, "buy", shares="2")

    assert too_many.status_code == 400
    assert b"Not enough cash. You have $350.00." in too_many.data
    assert exact.status_code == 302
    assert get_cash(app) == Decimal("0.00")
    assert len(get_transactions(app)) == 1


def test_can_sell_all_shares_but_not_more(app, trader):
    trade(trader, "buy", shares="2")

    too_many = trade(trader, "sell", shares="3")
    not_held = trade(trader, "sell", symbol="MSFT", shares="1")
    everything = trade(trader, "sell", shares="2")

    assert too_many.status_code == not_held.status_code == 400
    assert b"Not enough shares. You have 2 of AAPL." in too_many.data
    assert b"Not enough shares. You have 0 of MSFT." in not_held.data
    assert everything.status_code == 302
    assert get_cash(app) == Decimal("1000.00")
    assert "No holdings yet." in detail_page(trader)


@pytest.mark.parametrize("action", ["buy", "sell"])
@pytest.mark.parametrize(
    ("symbol", "shares", "message"),
    [
        ("", "1", b"Please enter a stock symbol, such as AAPL."),
        ("   ", "1", b"Please enter a stock symbol, such as AAPL."),
        ("AA PL", "1", b"Please enter a stock symbol, such as AAPL."),
        ("<b>", "1", b"Please enter a stock symbol, such as AAPL."),
        ("ABCDEFGHIJK", "1", b"Please enter a stock symbol, such as AAPL."),
        ("AAPL", "", b"Shares must be a whole number."),
        ("AAPL", "abc", b"Shares must be a whole number."),
        ("AAPL", "1.5", b"Shares must be a whole number."),
        ("AAPL", "0", b"Shares must be more than 0."),
        ("AAPL", "-1", b"Shares must be more than 0."),
    ],
)
def test_invalid_trade_changes_nothing(app, trader, action, symbol, shares, message):
    trade(trader, "buy")

    response = trade(trader, action, symbol=symbol, shares=shares)

    assert response.status_code == 400
    assert message in response.data
    assert get_cash(app) == Decimal("650.00")
    assert len(get_transactions(app)) == 1


def test_form_keeps_values_after_an_error(trader):
    page = trade(trader, "buy", symbol="NVDA", shares="99").data

    assert b'value="NVDA" placeholder' in page
    assert b'value="99"' in page


def test_detail_page_after_price_changes(trader, set_price):
    set_price("100")
    trade(trader, "buy", shares="2")
    set_price("200")
    trade(trader, "buy", shares="2")
    # The average price is now $150.00. Sell one share for a profit of $30.00.
    set_price("180")
    trade(trader, "sell", shares="1")
    set_price("140")

    page = detail_page(trader)

    assert "<h2>Stock Capital</h2><p>$420.00</p>" in page
    assert "<h2>Remaining Cash</h2><p>$580.00</p>" in page
    # $30.00 from the sale, and a loss of $10.00 on each of the three shares left.
    assert "<h2>Profit/Loss</h2><p>$0.00</p>" in page
    assert (
        "<td>AAPL</td><td>3</td><td>$150.00</td><td>$140.00</td><td>$420.00</td><td>-$30.00</td>"
        in page
    )
    assert "<td>AAPL</td><td>SELL</td><td>1</td><td>$180.00</td><td>$30.00</td>" in page
    assert "<td>AAPL</td><td>BUY</td><td>2</td><td>$200.00</td><td>-</td>" in page


def test_no_cent_is_lost_when_the_average_is_not_exact(trader, set_price):
    set_price("100.00")
    trade(trader, "buy", shares="1")
    set_price("100.01")
    trade(trader, "buy", shares="2")
    for _ in range(3):
        trade(trader, "sell", shares="1")

    page = detail_page(trader)

    # Paid $300.02 and received $300.03.
    assert "<h2>Remaining Cash</h2><p>$1,000.01</p>" in page
    assert "<h2>Profit/Loss</h2><p>$0.01</p>" in page


def test_history_is_newest_first(trader):
    trade(trader, "buy", symbol="MSFT", shares="1")
    trade(trader, "buy", symbol="TSLA", shares="1")

    history = detail_page(trader).split("Transaction History")[1]

    assert history.index("TSLA") < history.index("MSFT")


def test_other_user_cannot_trade(app, trader, bob):
    trade(trader, "buy")

    assert trade(bob, "buy").status_code == 404
    assert trade(bob, "sell").status_code == 404
    assert get_cash(app) == Decimal("650.00")
    assert len(get_transactions(app)) == 1


def test_deleting_a_portfolio_deletes_only_its_transactions(app, trader):
    trader.post("/portfolios/new", data={"name": "Savings", "cash": "1000"})
    trade(trader, "buy")
    trader.post("/portfolios/2/buy", data={"symbol": "MSFT", "shares": "1"})

    response = trader.post("/portfolios/1/delete")

    assert response.status_code == 302
    assert [t.symbol for t in get_transactions(app)] == ["MSFT"]


def test_simultaneous_sales_cannot_sell_the_same_shares_twice(tmp_path):
    # Threads need a real file, because an in-memory database shares one connection.
    server = PortfolioServer(
        "test-key", f"sqlite:///{tmp_path / 'test.db'}", FakePriceProvider()
    )
    server.app.config["WTF_CSRF_ENABLED"] = False
    alice = log_in_as(server.app, "alice")
    alice.post("/portfolios/new", data={"name": "Retirement", "cash": "1000"})
    trade(alice, "buy", shares="2")
    clients = [server.app.test_client() for _ in range(4)]
    for client in clients:
        client.post("/login", data={"username": "alice", "password": "secret"})

    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(lambda client: trade(client, "sell"), clients))

    assert sorted(r.status_code for r in responses) == [302, 400, 400, 400]
    assert get_cash(server.app) == Decimal("1000.00")
