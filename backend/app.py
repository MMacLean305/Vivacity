import os

import firebase_admin
import requests
from firebase_admin import auth, credentials
from flask import Flask
from flask_wtf.csrf import CSRFProtect

from config import (
    FIREBASE_API_KEY,
    PROJECT_ROOT,
    USDA_API_KEY,
    USDA_BASE,
    resolve_firebase_credentials_path,
)
from database import db
from error_handlers import register_error_handlers
from routes import register_routes


cred = credentials.Certificate(str(resolve_firebase_credentials_path()))
default_app = firebase_admin.initialize_app(cred)

app = Flask(
    __name__,
    template_folder="../frontend/templates",
    static_folder="../frontend/static",
)
app.secret_key = os.getenv("FLASK_SECRET_KEY")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    "sqlite:///vivacity.db",
)

csrf = CSRFProtect(app)
db.init_app(app)

with app.app_context():
    db.create_all()

register_error_handlers(app)
register_routes(app)


if __name__ == "__main__":
    app.run()
