from flask_sqlalchemy import SQLAlchemy

# Shared by every model, so each model file imports it from here.
db = SQLAlchemy()
