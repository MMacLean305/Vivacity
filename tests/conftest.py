import os
import sys
from pathlib import Path


os.environ["FLASK_SECRET_KEY"] = "test-secret"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["FIREBASE_API_KEY"] = "test-firebase-key"
os.environ["USDA_API_KEY"] = "test-usda-key"

backend_dir = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(backend_dir))

import firebase_admin
from firebase_admin import credentials


credentials.Certificate = lambda _path: object()
firebase_admin.initialize_app = lambda _cred=None: object()

import app as app_module
from database import db


def pytest_configure():
    app_module.app.config.update(TESTING=True)


import pytest


@pytest.fixture
def app():
    app_module.app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
    )

    with app_module.app.app_context():
        db.drop_all()
        db.create_all()

    yield app_module.app

    with app_module.app.app_context():
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def models():
    from models import Exercise, ExerciseLog, Food, FoodLog, SessionLog, User

    return {
        "Exercise": Exercise,
        "ExerciseLog": ExerciseLog,
        "Food": Food,
        "FoodLog": FoodLog,
        "SessionLog": SessionLog,
        "User": User,
    }
