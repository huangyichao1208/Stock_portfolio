from decimal import Decimal, InvalidOperation

from database import db
from portfolio import Portfolio


class PortfolioService:
    """Apply the portfolio rules and save portfolios to the database."""

    DEFAULT_CASH = Decimal("10000.00")
    MAX_CASH = Decimal("1000000000.00")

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

    def get_summary(self, portfolio):
        """Return the three amounts at the top of the detail page."""
        # Nothing can be bought yet, so no portfolio has any stock, profit, or loss.
        # TODO FR05: calculate both amounts from the holdings and transactions.
        # Stock capital: current price * shares, added up over every holding.
        # Profit/loss: (current price - average price) * shares for every holding,
        # plus (sell price - average price) * shares for every past sale.
        return {
            "stock_capital": Decimal("0.00"),
            "cash": portfolio.cash,
            "profit_loss": Decimal("0.00"),
        }

    def buy_stock(self, user_id, portfolio_id, symbol, shares):
        """Buy shares with the portfolio's cash. Return an error message, or None on success."""
        # TODO FR05: check the owner, the symbol, the shares, and that there is enough cash.
        # TODO FR05: reduce the cash, update the holding, and record the transaction.
        pass

    def sell_stock(self, user_id, portfolio_id, symbol, shares):
        """Sell shares the portfolio holds. Return an error message, or None on success."""
        # TODO FR05: check the owner, the symbol, and that there are enough shares.
        # TODO FR05: increase the cash, update the holding, and record the transaction.
        pass
