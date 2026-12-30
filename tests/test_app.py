import csv
import re
from io import StringIO
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import app as app_module
from database import db


def csrf_headers(client):
    response = client.get("/login")
    match = re.search(rb'<meta name="csrf-token" content="([^"]+)"', response.data)
    assert match is not None
    return {"X-CSRFToken": match.group(1).decode()}


def add_user(app, models, username="testuser", role="member", firebase_uid="firebase-1"):
    with app.app_context():
        user = models["User"](
            firebase_uid=firebase_uid,
            username=username,
            email=f"{username}@example.com",
            role=role,
        )
        db.session.add(user)
        db.session.commit()
        return user.id


def login_test_user(client, firebase_uid="firebase-1"):
    with client.session_transaction() as flask_session:
        flask_session["user_id"] = firebase_uid


def test_data_exports(client, app, models):
    from models import Exercise, ExerciseLog, Food, FoodLog, Preferences, SessionLog

    base = "/settings/data/export/"
    files = ("workouts.csv", "nutrition.csv", "data.json")
    for filename in files:
        assert client.get(base + filename).status_code == 401
    owner = add_user(app, models)
    other = add_user(app, models, username="other", firebase_uid="other")
    login_test_user(client)
    page = client.get("/settings/data").data
    for filename in files:
        assert (base + filename).encode() in page
        response = client.get(base + filename)
        assert response.status_code == 200
        assert "no-store" in response.headers["Cache-Control"]
        assert "attachment" in response.headers["Content-Disposition"]
        if filename.endswith(".csv"):
            assert len(response.text.splitlines()) == 1

    with app.app_context():
        food = Food(name="Rice, brown", calories=100, protein=4)
        exercise = Exercise(name="=test")
        db.session.add_all([food, exercise])
        for uid in (owner, other):
            workout = SessionLog(user_id=uid)
            db.session.add(workout)
            db.session.flush()
            db.session.add_all([
                ExerciseLog(session_id=workout.id, exercise_id=exercise.id, reps=uid),
                FoodLog(user_id=uid, food_id=food.id, quantity=1.5 if uid == owner else 3),
                Preferences(user_id=uid, theme="dark" if uid == owner else "light"),
            ])
        db.session.add(SessionLog(user_id=owner))
        db.session.commit()

    workouts = list(csv.DictReader(StringIO(client.get(base + files[0]).text)))
    assert len(workouts) == 2
    assert workouts[0]["exercise"] == "'=test"
    assert workouts[1]["exercise"] == ""
    meals = list(csv.DictReader(StringIO(client.get(base + files[1]).text)))
    assert len(meals) == 1
    assert meals[0]["food"] == "Rice, brown"
    assert float(meals[0]["calories_kcal"]) == 150
    data = client.get(base + files[2]).get_json()
    assert data["profile"]["username"] == "testuser"
    assert "firebase_uid" not in data["profile"]
    assert data["preferences"]["theme"] == "dark"
    assert [row["reps"] for row in data["workouts"]] == [owner, None]
    assert data["workouts"][0]["exercise"] == "=test"
    assert [row["protein_g"] for row in data["nutrition"]] == [6]


def test_delete_my_data(client, app, models):
    from models import ExerciseLog, FoodLog, Preferences, SessionLog, User

    owner = add_user(app, models)
    other = add_user(app, models, username="other", firebase_uid="other")
    with app.app_context():
        for uid in (owner, other):
            workout = SessionLog(user_id=uid)
            db.session.add(workout)
            db.session.flush()
            db.session.add_all([
                ExerciseLog(session_id=workout.id),
                FoodLog(user_id=uid, quantity=1),
                Preferences(user_id=uid, theme="dark"),
            ])
        db.session.commit()

    path = "/settings/data/delete"
    payload = {"confirmation": "DELETE"}
    headers = csrf_headers(client)
    assert client.post(path, headers=headers, data=payload).status_code == 302
    login_test_user(client)
    assert path.encode() in client.get("/settings/data").data
    assert client.post(path, data=payload).status_code == 400
    assert client.post(path, headers=headers).status_code == 400
    with app.app_context():
        assert SessionLog.query.count() == 2
    result = client.post(path, headers=headers, data=payload, follow_redirects=True)
    assert b"Workout and meal history deleted" in result.data
    with app.app_context():
        assert db.session.get(User, owner) is not None
        for model in (SessionLog, FoodLog, Preferences):
            assert model.query.one().user_id == other
        assert ExerciseLog.query.one().session_id == SessionLog.query.one().id


def test_landing_page(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"VIVACITY" in response.data


def test_preferences_api_reads_updates_validates_and_resets(client, app, models):
    from models import Preferences

    user_id = add_user(app, models)
    login_test_user(client)

    response = client.get("/api/preferences")
    assert response.status_code == 200
    assert response.get_json() == {
        "theme": "system",
        "contrast": "normal",
        "weight_unit": "kg",
        "distance_unit": "km",
        "energy_unit": "kcal",
        "time_format": "12h",
    }

    page = client.get("/dashboard")
    assert b'<html lang="en" data-theme="system" data-contrast="normal">' in page.data
    assert page.data.index(b"data-theme") < page.data.index(b"dashboard.css")

    headers = csrf_headers(client)
    updates = (
        ("/api/preferences/theme", {"theme": "dark"}),
        ("/api/preferences/contrast", {"contrast": "high"}),
        ("/api/preferences/weight-unit", {"weight_unit": "lb"}),
        ("/api/preferences/distance-unit", {"distance_unit": "km"}),
        ("/api/preferences/energy-unit", {"energy_unit": "kj"}),
        ("/api/preferences/time-format", {"time_format": "24h"}),
    )
    for path, payload in updates:
        response = client.patch(path, json=payload, headers=headers)
        assert response.status_code == 200

    assert client.get("/api/preferences").get_json() == {
        "theme": "dark",
        "contrast": "high",
        "weight_unit": "lb",
        "distance_unit": "km",
        "energy_unit": "kj",
        "time_format": "24h",
    }

    page = client.get("/dashboard")
    assert b'<html lang="en" data-theme="dark" data-contrast="high">' in page.data

    invalid_value = client.patch(
        "/api/preferences/theme",
        json={"theme": "neon"},
        headers=headers,
    )
    assert invalid_value.status_code == 400

    invalid_body = client.patch(
        "/api/preferences/theme",
        json=None,
        headers=headers,
    )
    assert invalid_body.status_code == 400
    assert invalid_body.get_json() == {"error": "A JSON object is required"}

    response = client.post("/api/preferences/reset", headers=headers)
    assert response.status_code == 200
    assert client.get("/api/preferences").get_json() == {
        "theme": "system",
        "contrast": "normal",
        "weight_unit": "kg",
        "distance_unit": "km",
        "energy_unit": "kcal",
        "time_format": "12h",
    }
    with app.app_context():
        assert Preferences.query.filter_by(user_id=user_id).count() == 1


def test_firebase_credentials_relative_paths_resolve_from_project_root():
    project_root = Path(app_module.__file__).resolve().parent.parent

    assert app_module.resolve_firebase_credentials_path("serviceAccountKey.json") == (
        project_root / "serviceAccountKey.json"
    )

    absolute_path = project_root / "credentials" / "firebase.json"
    assert app_module.resolve_firebase_credentials_path(str(absolute_path)) == absolute_path


def test_dashboard_redirects_anonymous_user(client):
    response = client.get("/dashboard")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_new_dashboard_pages_require_login_and_render_for_signed_in_users(client, app, models):
    for path in (
        "/calendar",
        "/workout",
        "/meal",
        "/settings",
        "/settings/profile",
        "/settings/account",
        "/settings/appearance",
        "/settings/data",
        "/create",
    ):
        response = client.get(path)
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/login")

    add_user(app, models)
    login_test_user(client)

    for path, heading in (
        ("/dashboard", b"Today's sessions"),
        ("/calendar", b"Calendar"),
        ("/workout", b"New workout"),
        ("/meal", b"Log a meal"),
        ("/settings", b"Settings"),
        ("/settings/profile", b'id="settings-section-title">Profile</h2>'),
        ("/settings/account", b'id="settings-section-title">Account</h2>'),
        ("/settings/appearance", b'id="settings-section-title">Appearance</h2>'),
        ("/settings/preferences", b'id="settings-section-title">Preferences</h2>'),
    ):
        response = client.get(path)
        assert response.status_code == 200
        assert heading in response.data
        assert b"Main navigation" in response.data
        assert b">Workout</a>" in response.data
        assert b">Meal</a>" in response.data
    data_page = client.get("/settings/data").data
    assert b'id="settings-section-title">Data</h2>' not in data_page
    assert b"<h3>Export data</h3>" in data_page

    appearance = client.get("/settings/appearance")
    assert b'id="preference-theme"' in appearance.data
    assert b'id="preference-contrast"' in appearance.data
    assert b'id="preference-weight-unit"' not in appearance.data
    assert b"settings.js" in appearance.data

    settings = client.get("/settings")
    for section in (b"Profile", b"Account", b"Appearance", b"Preferences", b"Data"):
        assert section in settings.data
    assert b'id="settings-preferences"' in settings.data
    for preference in (
        b'id="preference-weight-unit"',
        b'id="preference-distance-unit"',
        b'id="preference-energy-unit"',
        b'id="preference-time-format"',
    ):
        assert preference in settings.data
    assert b"settings-empty-panel" not in settings.data
    assert b"Account details" not in settings.data
    assert client.get("/settings/unknown").status_code == 404

    legacy_create = client.get("/create")
    assert legacy_create.status_code == 302
    assert legacy_create.headers["Location"].endswith("/workout")

    legacy_meal = client.get("/create?date=2025-03-12")
    assert legacy_meal.status_code == 302
    assert legacy_meal.headers["Location"].endswith("/meal?date=2025-03-12")


def test_calendar_api_summarizes_workouts_and_food_logs(client, app, models):
    user_id = add_user(app, models)
    login_test_user(client)

    with app.app_context():
        workout = models["SessionLog"](
            user_id=user_id,
            date=datetime(2025, 3, 12, 14, 30, tzinfo=timezone.utc),
        )
        food = models["Food"](
            fdcId=123,
            name="Oats",
            calories=150,
            fats=3,
            protein=5,
            carbs=27,
        )
        db.session.add_all([workout, food])
        db.session.flush()
        food_log = models["FoodLog"](
            user_id=user_id,
            food_id=food.id,
            quantity=1,
            date=date(2025, 3, 12),
        )
        db.session.add(food_log)
        db.session.commit()

    response = client.get("/api/calendar?month=2025-03")

    assert response.status_code == 200
    assert response.get_json() == {
        "month": "2025-03",
        "days": [
            {"date": "2025-03-12", "session_count": 1, "food_count": 1}
        ],
    }


def test_calendar_api_rejects_invalid_month(client, app, models):
    add_user(app, models)
    login_test_user(client)

    response = client.get("/api/calendar?month=2025-13")

    assert response.status_code == 400
    assert response.get_json() == {"error": "Invalid month; expected YYYY-MM"}


def test_register_creates_firebase_and_database_user(client, app, models, monkeypatch):
    monkeypatch.setattr(
        app_module.auth,
        "create_user",
        lambda email, password: SimpleNamespace(uid="firebase-new"),
    )

    response = client.post(
        "/api/auth/register",
        headers=csrf_headers(client),
        json={
            "email": "new@example.com",
            "username": "newuser",
            "password": "password123",
        },
    )

    assert response.status_code == 201
    assert response.get_json() == {"uid": "firebase-new"}

    with app.app_context():
        user = models["User"].query.filter_by(username="newuser").first()
        assert user is not None
        assert user.firebase_uid == "firebase-new"
        assert user.role == "member"


def test_register_rolls_back_and_reports_failure(client, monkeypatch):
    def fail_registration(**_kwargs):
        raise RuntimeError("Firebase unavailable")

    monkeypatch.setattr(app_module.auth, "create_user", fail_registration)

    response = client.post(
        "/register",
        headers=csrf_headers(client),
        json={
            "email": "failure@example.com",
            "username": "failure",
            "password": "password123",
        },
    )

    assert response.status_code == 400
    assert response.get_json() == {"error": "Registration failed"}


def test_login_success_stores_firebase_uid(client, app, models, monkeypatch):
    add_user(app, models)

    class LoginResponse:
        status_code = 200

        @staticmethod
        def json():
            return {"localId": "firebase-1"}

    monkeypatch.setattr(app_module.requests, "post", lambda *args, **kwargs: LoginResponse())

    response = client.post(
        "/api/auth/login",
        headers=csrf_headers(client),
        json={"username": "testuser", "password": "password123"},
    )

    assert response.status_code == 200
    assert response.get_json() == {"message": "Login successful"}
    with client.session_transaction() as flask_session:
        assert flask_session["user_id"] == "firebase-1"


def test_login_rejects_unknown_user(client):
    response = client.post(
        "/login",
        headers=csrf_headers(client),
        json={"username": "missing", "password": "password123"},
    )

    assert response.status_code == 401
    assert response.get_json() == {"error": "Invalid username or password"}


def test_workout_session_crud(client, app, models):
    user_id = add_user(app, models)
    login_test_user(client)

    created = client.post("/api/sessions", headers=csrf_headers(client))
    assert created.status_code == 201
    session_id = created.get_json()["id"]

    with app.app_context():
        exercise = models["Exercise"](name="Squat")
        db.session.add(exercise)
        db.session.flush()
        db.session.add(
            models["ExerciseLog"](
                session_id=session_id,
                exercise_id=exercise.id,
                sets=3,
                reps=10,
                weight=100,
            )
        )
        db.session.commit()

    sessions = client.get("/api/sessions")
    assert sessions.status_code == 200
    assert len(sessions.get_json()) == 1
    assert sessions.get_json()[0]["id"] == session_id
    assert sessions.get_json()[0]["exercise_count"] == 1

    with app.app_context():
        session_log = db.session.get(models["SessionLog"], session_id)
        assert session_log.user_id == user_id

    deleted = client.delete(
        f"/api/sessions/{session_id}",
        headers=csrf_headers(client),
    )
    assert deleted.status_code == 204
    assert client.get("/api/sessions").get_json() == []


def test_exercise_log_validates_values_and_prevents_cross_user_access(client, app, models):
    add_user(app, models)
    add_user(app, models, username="other", firebase_uid="firebase-2")
    login_test_user(client)

    with app.app_context():
        exercise = models["Exercise"](
            name="Bench Press",
            muscle_group="Chest",
            description="Press a barbell",
        )
        db.session.add(exercise)

        user = models["User"].query.filter_by(firebase_uid="firebase-1").first()
        workout = models["SessionLog"](user_id=user.id)
        db.session.add(workout)
        db.session.commit()
        exercise_id = exercise.id
        session_id = workout.id

    invalid = client.post(
        "/api/exercise-logs",
        headers=csrf_headers(client),
        json={
            "session_id": session_id,
            "exercise_id": exercise_id,
            "sets": 0,
            "reps": 10,
            "weight": 135,
        },
    )
    assert invalid.status_code == 400

    created = client.post(
        "/api/exercise-logs",
        headers=csrf_headers(client),
        json={
            "session_id": session_id,
            "exercise_id": exercise_id,
            "sets": 3,
            "reps": 10,
            "weight": 135,
        },
    )
    assert created.status_code == 201
    log_id = created.get_json()["id"]

    updated = client.patch(
        f"/api/exercise-logs/{log_id}",
        headers=csrf_headers(client),
        json={"sets": 4, "reps": 8, "weight": 145},
    )
    assert updated.status_code == 200
    assert updated.get_json() == {
        "id": log_id,
        "session_id": session_id,
        "exercise_id": exercise_id,
        "sets": 4,
        "reps": 8,
        "weight": 145,
    }

    with client.session_transaction() as flask_session:
        flask_session["user_id"] = "firebase-2"

    forbidden = client.get(f"/api/exercise-logs/{log_id}")
    assert forbidden.status_code == 404

    login_test_user(client)
    deleted = client.delete(
        f"/api/exercise-logs/{log_id}",
        headers=csrf_headers(client),
    )
    assert deleted.status_code == 204
    missing = client.delete(
        f"/api/exercise-logs/{log_id}",
        headers=csrf_headers(client),
    )
    assert missing.status_code == 404


def test_food_log_search_create_edit_and_delete(client, app, models, monkeypatch):
    add_user(app, models)
    login_test_user(client)

    class SearchResponse:
        status_code = 200

        @staticmethod
        def json():
            return {
                "foods": [
                    {
                        "fdcId": 123,
                        "description": "Chicken Breast",
                        "foodNutrients": [
                            {"nutrientNumber": "208", "value": 165}
                        ],
                    }
                ]
            }

    monkeypatch.setattr(app_module.requests, "get", lambda *args, **kwargs: SearchResponse())

    search = client.get("/api/foods?search=chicken")
    assert search.status_code == 200
    assert search.get_json()[0]["fdc_id"] == 123

    class FoodResponse:
        status_code = 200

        @staticmethod
        def json():
            return {
                "description": "Chicken Breast",
                "foodNutrients": [
                    {"nutrient": {"number": "208"}, "amount": 165},
                    {"nutrient": {"number": "204"}, "amount": 3.6},
                    {"nutrient": {"number": "203"}, "amount": 31},
                    {"nutrient": {"number": "205"}, "amount": 0},
                ],
            }

    monkeypatch.setattr(app_module.requests, "get", lambda *args, **kwargs: FoodResponse())

    created = client.post(
        "/api/food-logs",
        headers=csrf_headers(client),
        json={"fdc_id": 123, "servings": 1, "date": "2026-12-21"},
    )
    assert created.status_code == 201
    log_id = created.get_json()["id"]

    updated = client.patch(
        f"/api/food-logs/{log_id}",
        headers=csrf_headers(client),
        json={"servings": 2},
    )
    assert updated.status_code == 200
    assert updated.get_json()["servings"] == 2

    deleted = client.delete(
        f"/api/food-logs/{log_id}",
        headers=csrf_headers(client),
    )
    assert deleted.status_code == 204
    assert client.get("/api/food-logs?date=2026-12-21").get_json() == []


def test_admin_can_delete_user_but_member_cannot(client, app, models):
    admin_id = add_user(app, models, username="admin", role="admin", firebase_uid="firebase-admin")
    member_id = add_user(app, models, username="member", role="member", firebase_uid="firebase-member")
    login_test_user(client, "firebase-member")

    denied = client.delete(
        "/api/admin/delete",
        headers=csrf_headers(client),
        json={"id": admin_id},
    )
    assert denied.status_code == 403

    login_test_user(client, "firebase-admin")
    deleted = client.delete(
        f"/api/users/{member_id}",
        headers=csrf_headers(client),
    )
    assert deleted.status_code == 204

    with app.app_context():
        assert db.session.get(models["User"], member_id) is None


def test_legacy_food_log_item_routes_remain_supported(client, app, models):
    user_id = add_user(app, models)
    login_test_user(client)

    with app.app_context():
        food = models["Food"](
            fdcId=123,
            name="Chicken Breast",
            calories=165,
            fats=3.6,
            protein=31,
            carbs=0,
        )
        db.session.add(food)
        db.session.flush()
        log = models["FoodLog"](user_id=user_id, food_id=food.id, quantity=1)
        db.session.add(log)
        db.session.commit()
        log_id = log.id

    updated = client.patch(
        "/api/food-logs",
        headers=csrf_headers(client),
        json={"id": log_id, "servings": 2},
    )
    assert updated.status_code == 200
    assert updated.get_json()["servings"] == 2

    deleted = client.delete(
        "/api/food-logs",
        headers=csrf_headers(client),
        json={"id": log_id},
    )
    assert deleted.status_code == 204


def test_invalid_food_log_date_returns_json_client_error(client, app, models):
    add_user(app, models)
    login_test_user(client)

    response = client.get("/api/food-logs?date=not-a-date")

    assert response.status_code == 400
    assert response.get_json() == {"error": "Invalid date"}


def test_unknown_api_route_returns_json_error(client):
    response = client.get("/api/not-a-route")

    assert response.status_code == 404
    assert response.get_json() == {"error": "Not found"}


def test_api_unsupported_media_type_returns_json_error(client, app, models):
    add_user(app, models)
    login_test_user(client)

    response = client.post(
        "/api/food-logs",
        headers=csrf_headers(client),
        data="not-json",
        content_type="text/plain",
    )

    assert response.status_code == 415
    assert response.get_json() == {"error": "Unsupported media type"}


def test_state_changing_request_requires_valid_csrf_token(client):
    missing_token = client.post("/register", json={})
    assert missing_token.status_code == 400
    assert missing_token.get_json() == {"error": "CSRF validation failed"}

    invalid_token = client.post(
        "/register",
        headers={"X-CSRFToken": "invalid"},
        json={},
    )
    assert invalid_token.status_code == 400
    assert invalid_token.get_json() == {"error": "CSRF validation failed"}
