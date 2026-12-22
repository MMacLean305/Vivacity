from flask import request
from database import db
from models import Preferences
from services.users import get_current_user


def _get_json_object():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def get_preferences():
    user = get_current_user()
    if not user:
        return {"error": "User not authenticated"}, 401

    preferences = Preferences.query.filter_by(user_id=user.id).first()
    if not preferences:
        # Create default preferences if none exist
        preferences = Preferences(user_id=user.id)
        db.session.add(preferences)
        db.session.commit()

    return {
        "theme": preferences.theme,
        "contrast": preferences.contrast,
        "weight_unit": preferences.weight_unit,
        "distance_unit": preferences.distance_unit,
        "energy_unit": preferences.energy_unit,
        "time_format": preferences.time_format
    }, 200

def edit_theme():
    user = get_current_user()
    if not user:
        return {"error": "User not authenticated"}, 401

    data = _get_json_object()
    if data is None:
        return {"error": "A JSON object is required"}, 400
    new_theme = data.get("theme")
    if new_theme not in ["light", "dark", "system"]:
        return {"error": "Invalid theme value"}, 400

    preferences = Preferences.query.filter_by(user_id=user.id).first()
    if not preferences:
        preferences = Preferences(user_id=user.id)
        db.session.add(preferences)

    preferences.theme = new_theme
    db.session.commit()

    return {"message": "Theme updated successfully"}, 200

def edit_contrast():
    user = get_current_user()
    if not user:
        return {"error": "User not authenticated"}, 401

    data = _get_json_object()
    if data is None:
        return {"error": "A JSON object is required"}, 400
    new_contrast = data.get("contrast")
    if new_contrast not in ["normal", "high"]:
        return {"error": "Invalid contrast value"}, 400

    preferences = Preferences.query.filter_by(user_id=user.id).first()
    if not preferences:
        preferences = Preferences(user_id=user.id)
        db.session.add(preferences)

    preferences.contrast = new_contrast
    db.session.commit()

    return {"message": "Contrast updated successfully"}, 200

def edit_weight_unit():
    user = get_current_user()
    if not user:
        return {"error": "User not authenticated"}, 401

    data = _get_json_object()
    if data is None:
        return {"error": "A JSON object is required"}, 400
    new_weight_unit = data.get("weight_unit")
    if new_weight_unit not in ["kg", "lb"]:
        return {"error": "Invalid weight unit value"}, 400

    preferences = Preferences.query.filter_by(user_id=user.id).first()
    if not preferences:
        preferences = Preferences(user_id=user.id)
        db.session.add(preferences)

    preferences.weight_unit = new_weight_unit
    db.session.commit()

    return {"message": "Weight unit updated successfully"}, 200

def edit_distance_unit():
    user = get_current_user()
    if not user:
        return {"error": "User not authenticated"}, 401

    data = _get_json_object()
    if data is None:
        return {"error": "A JSON object is required"}, 400
    new_distance_unit = data.get("distance_unit")
    if new_distance_unit not in ["km", "mi"]:
        return {"error": "Invalid distance unit value"}, 400

    preferences = Preferences.query.filter_by(user_id=user.id).first()
    if not preferences:
        preferences = Preferences(user_id=user.id)
        db.session.add(preferences)

    preferences.distance_unit = new_distance_unit
    db.session.commit()

    return {"message": "Distance unit updated successfully"}, 200

def edit_energy_unit():
    user = get_current_user()
    if not user:
        return {"error": "User not authenticated"}, 401

    data = _get_json_object()
    if data is None:
        return {"error": "A JSON object is required"}, 400
    new_energy_unit = data.get("energy_unit")
    if new_energy_unit not in ["kcal", "kj"]:
        return {"error": "Invalid energy unit value"}, 400

    preferences = Preferences.query.filter_by(user_id=user.id).first()
    if not preferences:
        preferences = Preferences(user_id=user.id)
        db.session.add(preferences)

    preferences.energy_unit = new_energy_unit
    db.session.commit()

    return {"message": "Energy unit updated successfully"}, 200

def edit_time_format():
    user = get_current_user()
    if not user:
        return {"error": "User not authenticated"}, 401

    data = _get_json_object()
    if data is None:
        return {"error": "A JSON object is required"}, 400
    new_time_format = data.get("time_format")
    if new_time_format not in ["12h", "24h"]:
        return {"error": "Invalid time format value"}, 400

    preferences = Preferences.query.filter_by(user_id=user.id).first()
    if not preferences:
        preferences = Preferences(user_id=user.id)
        db.session.add(preferences)

    preferences.time_format = new_time_format
    db.session.commit()

    return {"message": "Time format updated successfully"}, 200

def reset_preferences():
    user = get_current_user()
    if not user:
        return {"error": "User not authenticated"}, 401

    preferences = Preferences.query.filter_by(user_id=user.id).first()
    if preferences:
        db.session.delete(preferences)
        db.session.commit()

    # Create default preferences
    default_preferences = Preferences(user_id=user.id)
    db.session.add(default_preferences)
    db.session.commit()

    return {"message": "Preferences reset to default successfully"}, 200


def register_routes(app):
    app.add_url_rule(
        "/api/preferences",
        endpoint="get_preferences",
        view_func=get_preferences,
        methods=["GET"],
    )
    app.add_url_rule(
        "/api/preferences/theme",
        endpoint="edit_theme",
        view_func=edit_theme,
        methods=["PATCH"],
    )
    app.add_url_rule(
        "/api/preferences/contrast",
        endpoint="edit_contrast",
        view_func=edit_contrast,
        methods=["PATCH"],
    )
    app.add_url_rule(
        "/api/preferences/weight-unit",
        endpoint="edit_weight_unit",
        view_func=edit_weight_unit,
        methods=["PATCH"],
    )
    app.add_url_rule(
        "/api/preferences/distance-unit",
        endpoint="edit_distance_unit",
        view_func=edit_distance_unit,
        methods=["PATCH"],
    )
    app.add_url_rule(
        "/api/preferences/energy-unit",
        endpoint="edit_energy_unit",
        view_func=edit_energy_unit,
        methods=["PATCH"],
    )
    app.add_url_rule(
        "/api/preferences/time-format",
        endpoint="edit_time_format",
        view_func=edit_time_format,
        methods=["PATCH"],
    )
    app.add_url_rule(
        "/api/preferences/reset",
        endpoint="reset_preferences",
        view_func=reset_preferences,
        methods=["POST"],
    )