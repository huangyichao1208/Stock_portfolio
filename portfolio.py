from database import db


class Portfolio(db.Model):
    """A portfolio owned by one user. Each object is one row in the portfolios table."""

    __tablename__ = "portfolios"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String, nullable=False)
    # Numeric gives a Decimal in Python. A float cannot store most cents exactly.
    cash = db.Column(db.Numeric(12, 2), nullable=False)
    # Every buy and sell, oldest first. This adds no column to the portfolios table.
    # The cascade deletes the transactions together with their portfolio.
    transactions = db.relationship(
        "Transaction", order_by="Transaction.id", cascade="all, delete-orphan"
    )
