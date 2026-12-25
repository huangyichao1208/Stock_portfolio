from werkzeug.security import check_password_hash, generate_password_hash

from database import db


class User(db.Model):
    """A registered account. Each object is one row in the users table."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String, unique=True, nullable=False)
    password_hash = db.Column(db.String, nullable=False)

    def set_password(self, password):
        """Store a hash of the password, never the password itself."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Return True if the password matches the stored hash."""
        return check_password_hash(self.password_hash, password)
