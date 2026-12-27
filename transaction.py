from datetime import datetime, timezone

from database import db


class Transaction(db.Model):
    """One past buy or sell. Each object is one row in the transactions table.

    Rows are only added, never changed, so the holdings can always be calculated from them.
    """

    __tablename__ = "transactions"

    BUY = "BUY"
    SELL = "SELL"

    id = db.Column(db.Integer, primary_key=True)
    portfolio_id = db.Column(
        db.Integer, db.ForeignKey("portfolios.id"), nullable=False, index=True
    )
    symbol = db.Column(db.String, nullable=False)
    type = db.Column(db.String, nullable=False)
    shares = db.Column(db.Integer, nullable=False)
    # The price of one share at the time of the trade. It stays the same when the market moves.
    # Four decimal places, because a real price can be more exact than one cent.
    price = db.Column(db.Numeric(12, 4), nullable=False)
    # What these shares cost to buy, in total. For a sale, this is their average cost,
    # so the profit is still known after the shares are gone.
    cost = db.Column(db.Numeric(12, 2), nullable=False)
    # Always UTC. SQLite does not store the time zone.
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    @property
    def amount(self):
        """Return the total money paid or received, in dollars and cents."""
        return round(self.price * self.shares, 2)

    @property
    def profit_loss(self):
        """Return the profit or loss of a sale. A buy has none yet, so it returns None."""
        if self.type == self.BUY:
            return None
        return self.amount - self.cost
