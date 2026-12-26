from sqlalchemy.exc import IntegrityError

from database import db
from user import User


class UserService:
    """Apply the account rules and save users to the database."""

    MIN_PASSWORD_LENGTH = 4

    def register(self, username, password, confirm):
        """Create an account. Return an error message, or None on success."""
        username = username.strip()

        if not username or not password or not confirm:
            return "Please fill in every field."
        if len(password) < self.MIN_PASSWORD_LENGTH:
            return f"Password must be at least {self.MIN_PASSWORD_LENGTH} characters."
        if password != confirm:
            return "Passwords do not match."

        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            # The username column is unique, so the database rejects a duplicate.
            db.session.rollback()
            return "This username is already taken."
        return None

    def login(self, username, password):
        """Return the User if the username and password are correct, otherwise None."""
        # Registration removes surrounding spaces, so login does the same.
        user = User.query.filter_by(username=username.strip()).first()
        if user is None or not user.check_password(password):
            return None
        return user

    def get_user(self, user_id):
        """Return the User with this id, or None if it does not exist."""
        return db.session.get(User, user_id)
