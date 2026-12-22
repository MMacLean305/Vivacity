import requests

from config import USDA_API_KEY, USDA_BASE
from database import db
from models import Food


def get_food(fdc_id):
    food = Food.query.filter_by(fdcId=fdc_id).first()
    if food:
        return food
    try:
        response = requests.get(
            f"{USDA_BASE}/food/{fdc_id}",
            params={"api_key": USDA_API_KEY},
            timeout=10,
        )
    except requests.RequestException:
        return None
    if response.status_code != 200:
        return None

    data = response.json()
    calories = 0
    fats = 0
    protein = 0
    carbs = 0

    for nutrient in data.get("foodNutrients", []):
        nutrient_id = nutrient.get("nutrient", {}).get("number")
        amount = nutrient.get("amount")
        if amount is None:
            continue
        if nutrient_id == "208":
            calories = amount
        elif nutrient_id == "204":
            fats = amount
        elif nutrient_id == "203":
            protein = amount
        elif nutrient_id == "205":
            carbs = amount

    food = Food(
        fdcId=fdc_id,
        name=data.get("description", ""),
        calories=calories,
        fats=fats,
        protein=protein,
        carbs=carbs,
    )
    db.session.add(food)
    db.session.commit()
    return food
