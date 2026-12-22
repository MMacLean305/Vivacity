from flask import request

from models import Exercise


def get_exercises():
    input_ = request.args.get("search", "")
    exercises = Exercise.query.filter(Exercise.name.ilike(f"%{input_}%")).all()

    res = []
    for exercise in exercises:
        res.append(
            {
                "id": exercise.id,
                "name": exercise.name,
                "muscle_group": exercise.muscle_group,
                "description": exercise.description,
            }
        )
    return res, 200


def register_routes(app):
    app.add_url_rule(
        "/api/exercises",
        endpoint="get_exercises",
        view_func=get_exercises,
        methods=["GET"],
    )
