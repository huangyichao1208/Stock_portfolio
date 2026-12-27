import re
from decimal import Decimal, InvalidOperation

from database import db
from portfolio import Portfolio
from price_provider import NotUSStock, PriceError
from transaction import Transaction


class PortfolioService:
    """Apply the portfolio rules and save portfolios to the database."""

    DEFAULT_CASH = Decimal("10000.00")
    MAX_CASH = Decimal("1000000000.00")
    # Suggestions on the Buy page: seven big US technology companies. Others can be typed in.
    SUGGESTED_SYMBOLS = ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA"]

    def __init__(self, price_provider):
        self.price_provider = price_provider

    def list_portfolios(self, user_id):
        """Return this user's portfolios, oldest first. Never returns anyone else's."""
        return Portfolio.query.filter_by(user_id=user_id).order_by(Portfolio.id).all()

    def check_name(self, user_id, name, ignore_id=None):
        """Return an error message if this user cannot use this name, otherwise None.

        ignore_id is the portfolio being renamed, so it does not count as its own duplicate.
        """
        if not name:
            return "Please enter a portfolio name."
        for portfolio in self.list_portfolios(user_id):
            if portfolio.id != ignore_id and portfolio.name.lower() == name.lower():
                return "You already have a portfolio with this name."
        return None

    def create_portfolio(self, user_id, name, cash_text):
        """Create a portfolio. Return an error message, or None on success."""
        name = name.strip()
        cash_text = cash_text.strip()

        error = self.check_name(user_id, name)
        if error:
            return error

        try:
            cash = Decimal(cash_text) if cash_text else self.DEFAULT_CASH
        except InvalidOperation:
            return "Cash amount must be a number."
        # Decimal also accepts the words "NaN" and "Infinity", which are not amounts.
        if not cash.is_finite():
            return "Cash amount must be a number."
        if cash < 0:
            return "Cash amount cannot be negative."
        if cash > self.MAX_CASH:
            return f"Cash amount cannot be more than ${self.MAX_CASH:,.2f}."

        db.session.add(Portfolio(user_id=user_id, name=name, cash=round(cash, 2)))
        db.session.commit()
        return None

    def get_portfolio(self, user_id, portfolio_id):
        """Return the portfolio if it belongs to this user, otherwise None."""
        # Search by BOTH id and user_id. Searching by id alone would let a user open
        # someone else's portfolio by changing the number in the URL (IDOR).
        return Portfolio.query.filter_by(id=portfolio_id, user_id=user_id).first()

    def update_portfolio(self, user_id, portfolio_id, name):
        """Rename one of this user's portfolios. Return an error message, or None on success.

        The name is the only thing that can change, so this method does not accept a cash amount.
        """
        portfolio = self.get_portfolio(user_id, portfolio_id)
        if portfolio is None:
            return "Portfolio not found."

        name = name.strip()
        error = self.check_name(user_id, name, ignore_id=portfolio.id)
        if error:
            return error

        portfolio.name = name
        db.session.commit()
        return None

    def delete_portfolio(self, user_id, portfolio_id):
        """Delete one of this user's portfolios. Return True if it was deleted."""
        portfolio = self.get_portfolio(user_id, portfolio_id)
        if portfolio is None:
            return False
        db.session.delete(portfolio)
        db.session.commit()
        return True

    def count_shares(self, portfolio):
        """Return the shares held of each stock and their cost, calculated from the history.

        For example: {"AAPL": {"shares": 3, "cost": Decimal("525.00")}}
        """
        held = {}
        for transaction in portfolio.transactions:
            stock = held.setdefault(transaction.symbol, {"shares": 0, "cost": Decimal("0.00")})
            if transaction.type == Transaction.BUY:
                stock["shares"] += transaction.shares
                stock["cost"] += transaction.cost
            else:
                stock["shares"] -= transaction.shares
                stock["cost"] -= transaction.cost
        # A stock that was sold completely is no longer a holding.
        return {symbol: stock for symbol, stock in held.items() if stock["shares"] > 0}

    def get_holdings(self, portfolio):
        """Return one dictionary for each row of the Holdings table.

        Without a price, the three amounts that depend on it are None.
        """
        holdings = []
        for symbol, stock in self.count_shares(portfolio).items():
            try:
                price = self.price_provider.get_price(symbol)
            except PriceError:
                price = value = profit_loss = None
            else:
                value = round(price * stock["shares"], 2)
                profit_loss = value - stock["cost"]
            holdings.append(
                {
                    "symbol": symbol,
                    "shares": stock["shares"],
                    "average_price": stock["cost"] / stock["shares"],
                    "current_price": price,
                    "current_value": value,
                    "profit_loss": profit_loss,
                }
            )
        return holdings

    def get_summary(self, portfolio, holdings):
        """Return the three amounts at the top of the detail page."""
        # A total that leaves out a stock would be misleading, so show none at all.
        if any(h["current_price"] is None for h in holdings):
            return {"stock_capital": None, "cash": portfolio.cash, "profit_loss": None}

        stock_capital = sum((h["current_value"] for h in holdings), Decimal("0.00"))
        # Profit or loss on the shares still held, plus the result of every past sale.
        profit_loss = sum((h["profit_loss"] for h in holdings), Decimal("0.00"))
        for transaction in portfolio.transactions:
            if transaction.type == Transaction.SELL:
                profit_loss += transaction.profit_loss
        return {
            "stock_capital": stock_capital,
            "cash": portfolio.cash,
            "profit_loss": profit_loss,
        }

    def clean_symbol(self, symbol):
        """Return the one spelling used for a stock, so " aapl " and "AAPL" are the same."""
        # Share classes are written with a dash on some sites: BRK-B is saved as BRK.B.
        return re.sub(r"-([ABC])$", r".\1", symbol.strip().upper())

    def check_symbol(self, symbol):
        """Return an error message if this does not look like a stock symbol, otherwise None."""
        # This checks only the format, such as AAPL or BRK.B. The price provider finds out
        # whether the stock exists.
        if not re.fullmatch(r"[A-Z][A-Z0-9.-]{0,9}", symbol):
            return "Please enter a stock symbol, such as AAPL."
        # After a dot, A, B, and C are share classes, such as BRK.B. Other endings are stock
        # exchanges, such as Toronto in SHOP.TO.
        if "." in symbol and not re.search(r"\.[ABC]$", symbol):
            return str(NotUSStock(symbol))
        return None

    def get_current_price(self, symbol):
        """Return (price, None), or (None, error message) if there is no price."""
        symbol = self.clean_symbol(symbol)
        error = self.check_symbol(symbol)
        if error:
            return None, error
        try:
            return self.price_provider.get_price(symbol), None
        except PriceError as error:
            return None, str(error)

    def check_trade(self, symbol, shares_text):
        """Return an error message if the form values are not valid, otherwise None."""
        error = self.check_symbol(symbol)
        if error:
            return error
        try:
            shares = int(shares_text)
        except ValueError:
            return "Shares must be a whole number."
        if shares <= 0:
            return "Shares must be more than 0."
        return None

    def lock_portfolio(self, user_id, portfolio_id):
        """Return the portfolio like get_portfolio(), but make other trades wait for this one.

        Without this, two sales sent at the same moment could both pass the share check.
        """
        # SQLite allows one writer at a time, so this update, which changes nothing, takes
        # the lock. Commit releases it. After an error, Flask-SQLAlchemy releases it when the
        # request ends.
        Portfolio.query.filter_by(id=portfolio_id, user_id=user_id).update(
            {"cash": Portfolio.cash}
        )
        # Forget what was loaded before the lock, because another trade may have changed it.
        db.session.expire_all()
        return self.get_portfolio(user_id, portfolio_id)

    def buy_stock(self, user_id, portfolio_id, symbol, shares_text):
        """Buy shares with the portfolio's cash. Return an error message, or None on success."""
        symbol = self.clean_symbol(symbol)
        error = self.check_trade(symbol, shares_text)
        if error:
            return error
        shares = int(shares_text)
        # The price always comes from the server, never from the form. Get it before the lock,
        # so a slow price source does not keep other users waiting.
        price, error = self.get_current_price(symbol)
        if error:
            return error

        portfolio = self.lock_portfolio(user_id, portfolio_id)
        if portfolio is None:
            return "Portfolio not found."
        cost = price * shares
        if cost > portfolio.cash:
            return f"Not enough cash. You have ${portfolio.cash:,.2f}."

        cost = round(cost, 2)
        portfolio.cash -= cost
        portfolio.transactions.append(
            Transaction(
                symbol=symbol, type=Transaction.BUY, shares=shares, price=price, cost=cost
            )
        )
        # One commit saves the cash and the transaction together, or neither of them.
        db.session.commit()
        return None

    def sell_stock(self, user_id, portfolio_id, symbol, shares_text):
        """Sell shares the portfolio holds. Return an error message, or None on success."""
        symbol = self.clean_symbol(symbol)
        error = self.check_trade(symbol, shares_text)
        if error:
            return error
        shares = int(shares_text)
        # The price always comes from the server, never from the form. Get it before the lock,
        # so a slow price source does not keep other users waiting.
        price, error = self.get_current_price(symbol)
        if error:
            return error

        portfolio = self.lock_portfolio(user_id, portfolio_id)
        if portfolio is None:
            return "Portfolio not found."
        held = self.count_shares(portfolio).get(symbol, {"shares": 0})
        if shares > held["shares"]:
            return f"Not enough shares. You have {held['shares']} of {symbol}."

        transaction = Transaction(
            symbol=symbol,
            type=Transaction.SELL,
            shares=shares,
            price=price,
            # The average cost of the shares being sold.
            cost=round(held["cost"] * shares / held["shares"], 2),
        )
        portfolio.cash += transaction.amount
        portfolio.transactions.append(transaction)
        db.session.commit()
        return None
