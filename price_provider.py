import logging
import math
import os
import re
import time
from decimal import Decimal

import requests

logger = logging.getLogger(__name__)

# Seconds to wait for one answer, so a slow price source cannot hold up a page for long.
TIMEOUT = 4


class PriceError(Exception):
    """No price was found. The text of the error can be shown to the user."""


class SymbolNotFound(PriceError):
    """The stock does not exist, so trying again will not help."""

    def __init__(self, symbol):
        super().__init__(f'Stock symbol "{symbol}" was not found.')


class NotUSStock(PriceError):
    """The stock is listed in another country, so its price may not be in US dollars."""

    def __init__(self, symbol):
        super().__init__(f'Only US stocks are supported, and "{symbol}" is not one.')


class PriceUnavailable(PriceError):
    """There is no price right now, but the stock may exist."""

    def __init__(self):
        super().__init__("Price is unavailable right now. Try again later.")


class SourceDown(PriceUnavailable):
    """The price source itself is not working, so other stocks would fail too."""


def to_price(number):
    """Turn a number from a price source into a Decimal, or None if it is not a price."""
    if not number or not math.isfinite(number) or number < 0:
        return None
    # Four decimal places, the same as the price column of the transactions table.
    return round(Decimal(str(number)), 4) or None


class FinnhubProvider:
    """Get prices from Finnhub, which needs an API key."""

    URL = "https://finnhub.io/api/v1/quote"

    def __init__(self, api_key):
        self.api_key = api_key

    def get_price(self, symbol):
        """Return the current price of one share, or raise a PriceError."""
        try:
            response = requests.get(
                self.URL,
                params={"symbol": symbol},
                # In a header, the key does not appear in URLs, error messages, or logs.
                headers={"X-Finnhub-Token": self.api_key},
                timeout=TIMEOUT,
                # Never pass the key on to another address.
                allow_redirects=False,
            )
            # 403 means the free plan does not cover this stock. Other stocks still work.
            if response.status_code == 403:
                raise PriceUnavailable()
            # 401 means a wrong key, and 429 means too many requests.
            if response.status_code != 200:
                logger.warning("Finnhub answered with status %s", response.status_code)
                raise SourceDown()
            number = response.json()["c"]  # c = current price
        except (requests.RequestException, KeyError) as error:
            logger.warning("Finnhub failed: %s", type(error).__name__)
            raise SourceDown() from None

        price = to_price(number)
        if price is None:
            # Finnhub answers 0 for a stock that does not exist.
            raise SymbolNotFound(symbol)
        return price


class YahooProvider:
    """Get prices from Yahoo Finance through the yfinance package. It needs no key."""

    def get_price(self, symbol):
        """Return the latest closing or current price of one share, or raise a PriceError."""
        # Imported here because yfinance is large. The site starts faster without it, and
        # uses less memory for as long as Finnhub answers everything.
        import yfinance as yf

        # Raise network errors. By default, yfinance hides them and returns an empty table.
        yf.config.debug.hide_exceptions = False
        # Yahoo writes share classes with a dash: BRK.B is BRK-B there.
        ticker = yf.Ticker(re.sub(r"\.([ABC])$", r"-\1", symbol))
        try:
            # Five days, because there are no prices on weekends and holidays.
            closes = ticker.history(period="5d", timeout=TIMEOUT)["Close"].dropna()
            currency = ticker.history_metadata.get("currency")
        except yf.exceptions.YFTickerMissingError:
            # Yahoo has no data. That alone does not prove that the stock does not exist.
            raise PriceUnavailable() from None
        except Exception as error:  # yfinance passes on many kinds of errors.
            logger.warning("Yahoo failed: %s", type(error).__name__)
            raise SourceDown() from None

        price = to_price(float(closes.iloc[-1])) if len(closes) else None
        if price is None:
            raise PriceUnavailable()
        # The site counts in US dollars, so a price in another currency would be wrong.
        if currency != "USD":
            raise NotUSStock(symbol)
        return price


class PriceProvider:
    """Find the current price of a stock. The rest of the site only calls get_price()."""

    # Seconds to remember a price, so a page with many stocks does not ask again every time.
    CACHE_SECONDS = 60
    # Seconds to skip a source that is down, so each stock does not wait for it again.
    PAUSE_SECONDS = 30

    def __init__(self, sources=None):
        if sources is None:
            # Finnhub first, then Yahoo. Without a key, only Yahoo.
            sources = [YahooProvider()]
            api_key = os.environ.get("FINNHUB_API_KEY", "").strip()
            if api_key:
                sources.insert(0, FinnhubProvider(api_key))
        self.sources = sources
        self.cache = {}  # symbol: (price, time it was found)
        self.paused_until = {}  # source: time it may be asked again

    def get_price(self, symbol):
        """Return the current price of one share as a Decimal.

        Raise SymbolNotFound, NotUSStock, or PriceUnavailable if there is none. There is no
        default price, because a trade must never use a made-up one.
        """
        if symbol in self.cache:
            price, found_at = self.cache[symbol]
            if time.monotonic() - found_at < self.CACHE_SECONDS:
                return price

        not_found = False
        for source in self.sources:
            if time.monotonic() < self.paused_until.get(source, 0):
                continue
            try:
                price = source.get_price(symbol)
            except SymbolNotFound:
                not_found = True
            except SourceDown:
                self.paused_until[source] = time.monotonic() + self.PAUSE_SECONDS
            except PriceUnavailable:
                pass
            else:
                self.cache[symbol] = (price, time.monotonic())
                return price

        if not_found:
            raise SymbolNotFound(symbol)
        raise PriceUnavailable()
