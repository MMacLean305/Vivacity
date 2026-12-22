import math
from datetime import date

import requests
from flask import request

from config import USDA_API_KEY, USDA_BASE
from database import db
from models import Food, FoodLog
from services.foods import get_food
from services.users import get_current_user


def get_food_logs():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication Error"}, 401

    try:
        day = date.fromisoformat(request.args.get("date")) if request.args.get("date") else date.today()
    except ValueError:
        return {"error": "Invalid date"}, 400
    logs = FoodLog.query.filter_by(user_id=user.id, date=day).all()

    res = []
    for log in logs:
        food = db.session.get(Food, log.food_id)
        res.append(
            {
                "id": log.id,
                "food_id": log.food_id,
                "food_name": food.name,
                "calories": food.calories,
                "protein": food.protein,
                "fat": food.fats,
                "carbs": food.carbs,
                "servings": log.quantity,
            }
        )
    return res, 200


def make_food_log():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication Error"}, 401

    data = request.get_json()
    if not isinstance(data, dict):
        return {"error": "Invalid request data"}, 400

    servings = data.get("servings")
    if type(servings) not in (int, float) or servings <= 0 or not math.isfinite(servings):
        return {"error": "Invalid servings"}, 400

    food = get_food(data.get("fdc_id"))
    if food is None:
        return {"error": "Invalid food"}, 400

    day = date.today()
    try:
        day = date.fromisoformat(data.get("date")) if data.get("date") else day
    except (ValueError, TypeError):
        return {"error": "Invalid date"}, 400

    new_entry = FoodLog(
        user_id=user.id,
        food_id=food.id,
        quantity=servings,
        date=day,
    )
    db.session.add(new_entry)
    db.session.commit()

    return {
        "id": new_entry.id,
        "food_id": food.id,
        "food_name": food.name,
        "calories": food.calories,
        "protein": food.protein,
        "fat": food.fats,
        "carbs": food.carbs,
        "servings": servings,
    }, 201


def delete_food_entry(log_id):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication required"}, 401

    if log_id is None:
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or type(data.get("id")) is not int:
            return {"error": "A valid food log ID is required"}, 400
        log_id = data["id"]

    log = db.session.get(FoodLog, log_id)
    if log is None or log.user_id != user.id:
        return {"error": "Food log not found"}, 404

    db.session.delete(log)
    db.session.commit()
    return "", 204


def search_foods():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication Error"}, 401

    query = request.args.get("search", "")
    if not query:
        return [], 200

    try:
        response = requests.get(
            f"{USDA_BASE}/foods/search",
            params={"query": query, "api_key": USDA_API_KEY},
            timeout=10,
        )
    except requests.RequestException:
        return {"error": "Food not Found"}, 502
    if response.status_code != 200:
        return {"error": "Food not Found"}, 502

    res = []
    for food in response.json().get("foods", []):
        calories = 0
        for nutrient in food.get("foodNutrients", []):
            if nutrient.get("nutrientNumber") == "208":
                calories = nutrient.get("value", 0)
                break
        res.append(
            {
                "fdc_id": food.get("fdcId"),
                "name": food.get("description"),
                "calories": calories,
            }
        )
    return res, 200


def edit_log(log_id):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication required"}, 401

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"error": "A JSON object is required"}, 400

    if log_id is None:
        if type(data.get("id")) is not int:
            return {"error": "A valid food log ID is required"}, 400
        log_id = data["id"]
    log = db.session.get(FoodLog, log_id)
    if log is None or log.user_id != user.id:
        return {"error": "Food log not found"}, 404

    servings = data.get("servings")
    if type(servings) not in (int, float) or servings <= 0 or not math.isfinite(servings):
        return {"error": "Invalid servings"}, 400

    log.quantity = servings
    db.session.commit()

    food = db.session.get(Food, log.food_id)
    return {
        "id": log.id,
        "food_id": food.id,
        "food_name": food.name,
        "calories": food.calories,
        "protein": food.protein,
        "fat": food.fats,
        "carbs": food.carbs,
        "servings": log.quantity,
    }, 200


def register_routes(app):
    app.add_url_rule(
        "/api/food-logs",
        endpoint="get_food_logs",
        view_func=get_food_logs,
        methods=["GET"],
    )
    app.add_url_rule(
        "/api/food-logs",
        endpoint="make_food_log",
        view_func=make_food_log,
        methods=["POST"],
    )
    app.add_url_rule(
        "/api/food-logs/<int:log_id>",
        endpoint="delete_food_entry",
        view_func=delete_food_entry,
        methods=["DELETE"],
    )
    app.add_url_rule(
        "/api/food-logs",
        endpoint="delete_food_entry",
        view_func=delete_food_entry,
        methods=["DELETE"],
        defaults={"log_id": None},
    )
    app.add_url_rule(
        "/api/foods",
        endpoint="search_foods",
        view_func=search_foods,
        methods=["GET"],
    )
    app.add_url_rule(
        "/api/food-logs/<int:log_id>",
        endpoint="edit_log",
        view_func=edit_log,
        methods=["PATCH"],
    )
    app.add_url_rule(
        "/api/food-logs",
        endpoint="edit_log",
        view_func=edit_log,
        methods=["PATCH"],
        defaults={"log_id": None},
    )
