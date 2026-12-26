"""Entry point for Gunicorn on the server. For local development, run main.py instead."""

from dotenv import load_dotenv

from main import PortfolioServer, load_secret_key

load_dotenv()

try:
    secret_key = load_secret_key()
except SystemExit as error:
    # Gunicorn restarts a worker forever after SystemExit, but stops after other errors.
    raise RuntimeError(str(error)) from None

app = PortfolioServer(secret_key).app
