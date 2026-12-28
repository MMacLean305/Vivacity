import csv
from datetime import date
from io import StringIO

from flask import Response, jsonify

from database import db
from models import Exercise, ExerciseLog, Food, FoodLog, Preferences, SessionLog
from services.users import get_current_user


def workout_rows(user_id):
    return db.session.execute(
        db.select(
            SessionLog.id.label("session_id"), SessionLog.date.label("session_date"),
            ExerciseLog.id.label("log_id"), ExerciseLog.date.label("logged_at"),
            Exercise.name.label("exercise"), Exercise.muscle_group,
            ExerciseLog.sets, ExerciseLog.reps, ExerciseLog.weight,
        )
        .select_from(SessionLog)
        .outerjoin(ExerciseLog, ExerciseLog.session_id == SessionLog.id)
        .outerjoin(Exercise, Exercise.id == ExerciseLog.exercise_id)
        .where(SessionLog.user_id == user_id)
        .order_by(SessionLog.date, SessionLog.id, ExerciseLog.id)
    )


def nutrition_rows(user_id):
    return db.session.execute(
        db.select(
            FoodLog.id.label("log_id"), FoodLog.date, Food.name.label("food"),
            Food.fdcId.label("fdc_id"), FoodLog.quantity.label("servings"),
            (Food.calories * FoodLog.quantity).label("calories_kcal"),
            (Food.protein * FoodLog.quantity).label("protein_g"),
            (Food.fats * FoodLog.quantity).label("fat_g"),
            (Food.carbs * FoodLog.quantity).label("carbs_g"),
        )
        .select_from(FoodLog)
        .outerjoin(Food, Food.id == FoodLog.food_id)
        .where(FoodLog.user_id == user_id)
        .order_by(FoodLog.date, FoodLog.id)
    )


def records(result):
    for row in result.mappings():
        yield {k: v.isoformat() if isinstance(v, date) else v for k, v in row.items()}


def csv_cell(value):
    # Keep catalog names from being interpreted as spreadsheet formulas.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def export_data(filename):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication required"}, 401

    if filename == "data.json":
        preferences = Preferences.query.filter_by(user_id=user.id).first()
        response = jsonify(
            profile={"username": user.username, "email": user.email, "role": user.role},
            preferences=preferences.to_dict() if preferences else {},
            workouts=list(records(workout_rows(user.id))),
            nutrition=list(records(nutrition_rows(user.id))),
        )
    else:
        result = workout_rows(user.id) if filename == "workouts.csv" else nutrition_rows(user.id)
        output = StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(result.keys())
        for row in records(result):
            writer.writerow(csv_cell(value) for value in row.values())
        response = Response(output.getvalue(), mimetype="text/csv")

    response.headers["Content-Disposition"] = f'attachment; filename="vivacity-{filename}"'
    response.headers["Cache-Control"] = "private, no-store"
    return response


def register_routes(app):
    app.add_url_rule(
        '/settings/data/export/<any("workouts.csv","nutrition.csv","data.json"):filename>',
        view_func=export_data,
    )
