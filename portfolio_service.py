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

    def create_portfolio(self, user_id, name, cash_text):
        """Create a portfolio. Return an error message, or None on success."""
        name = name.strip()
        cash_text = cash_text.strip()

        if not name:
            return "Please enter a portfolio name."
        if any(p.name.lower() == name.lower() for p in self.list_portfolios(user_id)):
            return "You already have a portfolio with this name."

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
        # TODO FR03: find the row by BOTH id and user_id. Searching by id alone would let a
        # user open someone else's portfolio by changing the number in the URL (IDOR).
        pass

    def update_portfolio(self, user_id, portfolio_id, name):
        """Rename one of this user's portfolios. Return an error message, or None on success."""
        # TODO FR03: use get_portfolio() to check the owner, then apply the same name rules
        # as create_portfolio(). Ignore the portfolio itself when looking for a duplicate name.
        pass

    def delete_portfolio(self, user_id, portfolio_id):
        """Delete one of this user's portfolios. Return True if it was deleted."""
        # TODO FR03: use get_portfolio() to check the owner before deleting.
        pass
