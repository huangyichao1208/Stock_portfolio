from decimal import Decimal


class PriceProvider:
    """Find the current price of a stock. The rest of the site only calls get_price()."""

    DEFAULT_PRICE = Decimal("175.00")

    def get_price(self, symbol):
        """Return the current price of one share as a Decimal."""
        # First choice: Finnhub. Second choice: yfinance. Both return None for now.
        price = self.get_finnhub_price(symbol)
        if price is None:
            price = self.get_yfinance_price(symbol)
        if price is None:
            # TODO FR06: once real prices work, decide what happens when both sources fail.
            # A trade should not silently use this made-up price.
            # TODO FR06: also reject symbols that do not exist. For now, any symbol that looks
            # valid, such as ABCD, gets this price.
            price = self.DEFAULT_PRICE
        return price

    def get_finnhub_price(self, symbol):
        """Return the price from Finnhub, or None if it is not available."""
        # TODO FR06: read FINNHUB_API_KEY from the environment. Without a key, return None.
        # TODO FR06: request the quote with a timeout, and return None if the request fails.
        # TODO FR06: return the price as Decimal(str(price)), or None if it is not above 0.
        pass

    def get_yfinance_price(self, symbol):
        """Return the price from yfinance, or None if it is not available."""
        # TODO FR06: run "uv add yfinance", then look up the latest price of the symbol.
        # TODO FR06: return the price as Decimal(str(price)), or None if the lookup fails.
        pass
