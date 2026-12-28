import math
from datetime import date, datetime, time, timezone

from flask import request, session

from database import db
from models import Exercise, ExerciseLog, FoodLog, SessionLog, User
from services.users import get_current_user


def make_session():
    firebase_uid = session.get("user_id")
    if firebase_uid is None:
        return {"error": "Authentication error"}, 401

    user = User.query.filter_by(firebase_uid=firebase_uid).first()
    if user is None:
        return {"error": "Invalid user"}, 404
    new_session = SessionLog(user_id=user.id)
    db.session.add(new_session)
    db.session.commit()
    return {"id": new_session.id, "session_id": new_session.id}, 201


def get_sessions():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    sessions = SessionLog.query.filter_by(user_id=user.id).order_by(SessionLog.date.desc()).all()
    exercise_counts = dict(
        db.session.query(ExerciseLog.session_id, db.func.count(ExerciseLog.id))
        .join(SessionLog, ExerciseLog.session_id == SessionLog.id)
        .filter(SessionLog.user_id == user.id)
        .group_by(ExerciseLog.session_id)
        .all()
    )
    result = []
    for workout in sessions:
        count = exercise_counts.get(workout.id, 0)
        result.append(
            {
                "id": workout.id,
                "date": workout.date.isoformat(),
                "exercise_count": count,
            }
        )

    return result, 200


def get_session(id):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    workout = SessionLog.query.filter_by(id=id, user_id=user.id).first()
    if workout is None:
        return {"error": "Session not found"}, 404
    log = ExerciseLog.query.filter_by(session_id=workout.id).all()
    result = {
        "id": workout.id,
        "session_id": workout.id,
        "date": workout.date.isoformat(),
        "exercises": [
            {
                "id": entry.id,
                "exercise_id": entry.exercise_id,
                "sets": entry.sets,
                "reps": entry.reps,
                "weight": entry.weight,
                "name": db.session.get(Exercise, entry.exercise_id).name,
            }
            for entry in log
        ],
    }
    return result


def delete_session(id):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    workout = SessionLog.query.filter_by(id=id, user_id=user.id).first()
    if workout is None:
        return {"error": "Session not found"}, 404
    ExerciseLog.query.filter_by(session_id=workout.id).delete()
    db.session.delete(workout)
    db.session.commit()
    return "", 204


def get_calendar_activity():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication required"}, 401

    month_value = request.args.get("month", date.today().strftime("%Y-%m"))
    try:
        month_start = datetime.strptime(month_value, "%Y-%m").date()
    except ValueError:
        return {"error": "Invalid month; expected YYYY-MM"}, 400

    if month_start.strftime("%Y-%m") != month_value:
        return {"error": "Invalid month; expected YYYY-MM"}, 400

    next_month_year = month_start.year + (1 if month_start.month == 12 else 0)
    next_month_number = 1 if month_start.month == 12 else month_start.month + 1
    next_month = date(next_month_year, next_month_number, 1)
    first_timestamp = datetime.combine(month_start, time.min, timezone.utc)
    next_timestamp = datetime.combine(next_month, time.min, timezone.utc)

    activity = {}
    sessions = SessionLog.query.filter(
        SessionLog.user_id == user.id,
        SessionLog.date >= first_timestamp,
        SessionLog.date < next_timestamp,
    ).all()
    for workout in sessions:
        day = workout.date.date().isoformat()
        activity.setdefault(day, {"session_count": 0, "food_count": 0})
        activity[day]["session_count"] += 1

    food_days = (
        db.session.query(FoodLog.date, db.func.count(FoodLog.id))
        .filter(
            FoodLog.user_id == user.id,
            FoodLog.date >= month_start,
            FoodLog.date < next_month,
        )
        .group_by(FoodLog.date)
        .all()
    )
    for day, count in food_days:
        day_key = day.isoformat()
        activity.setdefault(day_key, {"session_count": 0, "food_count": 0})
        activity[day_key]["food_count"] = count

    return {
        "month": month_value,
        "days": [
            {"date": day, **counts}
            for day, counts in sorted(activity.items())
        ],
    }, 200


def delete_sessions():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    deleted_sessions = clear_workouts(user.id)
    db.session.commit()
    return {
        "message": "All sessions deleted successfully",
        "deleted_sessions": deleted_sessions,
    }, 200


def clear_workouts(user_id):
    session_ids = db.select(SessionLog.id).where(SessionLog.user_id == user_id)
    ExerciseLog.query.filter(
        ExerciseLog.session_id.in_(session_ids)
        | ((ExerciseLog.session_id.is_(None)) & (ExerciseLog.user_id == user_id))
    ).delete(synchronize_session=False)
    return SessionLog.query.filter_by(user_id=user_id).delete(synchronize_session=False)


def make_exercise_log():
    firebase_uid = session.get("user_id")
    if firebase_uid is None:
        return {"error": "Authentication error"}, 401

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"error": "Invalid JSON"}, 400

    user = User.query.filter_by(firebase_uid=firebase_uid).first()
    if user is None:
        return {"error": "Invalid user"}, 404

    workout = db.session.get(SessionLog, data.get("session_id"))
    if workout is None:
        return {"error": "Invalid session"}, 404
    if workout.user_id != user.id:
        return {"error": "Authorization error"}, 403

    exercise = db.session.get(Exercise, data.get("exercise_id"))
    if exercise is None:
        return {"error": "Invalid exercise"}, 404

    reps = data.get("reps")
    if type(reps) != int or reps <= 0:
        return {"error": "Invalid rep number"}, 400
    sets = data.get("sets")
    if type(sets) != int or sets <= 0:
        return {"error": "Invalid set number"}, 400
    weight = data.get("weight")
    if (type(weight) != float and type(weight) != int) or weight < 0:
        return {"error": "Invalid weight"}, 400

    new_entry = ExerciseLog(
        session_id=workout.id,
        exercise_id=exercise.id,
        reps=reps,
        sets=sets,
        weight=weight,
    )
    db.session.add(new_entry)
    db.session.commit()
    return {"id": new_entry.id, "exerciselog_id": new_entry.id}, 201


def get_exercise_logs():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    log = (
        ExerciseLog.query.join(SessionLog, ExerciseLog.session_id == SessionLog.id)
        .filter(SessionLog.user_id == user.id)
        .all()
    )
    res = []
    for entry in log:
        res.append(
            {
                "id": entry.id,
                "session_id": entry.session_id,
                "exercise_id": entry.exercise_id,
                "sets": entry.sets,
                "reps": entry.reps,
                "weight": entry.weight,
            }
        )
    return res, 200


def get_exercise_log(id):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401

    log = (
        ExerciseLog.query.join(SessionLog, ExerciseLog.session_id == SessionLog.id)
        .filter(ExerciseLog.id == id, SessionLog.user_id == user.id)
        .first()
    )
    if log is None:
        return {"error": "Exercise log not found"}, 404
    res = {
        "id": log.id,
        "session_id": log.session_id,
        "exercise_id": log.exercise_id,
        "sets": log.sets,
        "reps": log.reps,
        "weight": log.weight,
    }
    return res, 200


def edit_exercise_log(id):
    changes = []
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    req = request.get_json(silent=True)
    if not isinstance(req, dict):
        return {"error": "Improper JSON"}, 400
    log = (
        ExerciseLog.query.join(SessionLog, ExerciseLog.session_id == SessionLog.id)
        .filter(ExerciseLog.id == id, SessionLog.user_id == user.id)
        .first()
    )
    if log is None:
        return {"error": "Exercise log not found"}, 404
    if "sets" in req:
        if type(req["sets"]) != int or req["sets"] < 0:
            return {"error": "Invalid sets entry"}, 400
        changes.append("sets")
    if "weight" in req:
        if (
            type(req["weight"]) not in (int, float)
            or not math.isfinite(req["weight"])
            or req["weight"] < 0
        ):
            return {"error": "Invalid weight entry"}, 400
        changes.append("weight")
    if "reps" in req:
        if type(req["reps"]) != int or req["reps"] < 0:
            return {"error": "Invalid reps entry"}, 400
        changes.append("reps")
    if not changes:
        return {"error": "No valid fields"}, 400
    for field in changes:
        setattr(log, field, req[field])
    db.session.commit()
    return {
        "id": log.id,
        "session_id": log.session_id,
        "exercise_id": log.exercise_id,
        "sets": log.sets,
        "reps": log.reps,
        "weight": log.weight,
    }, 200


def delete_exercise_log(id):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    log = (
        ExerciseLog.query.join(SessionLog, ExerciseLog.session_id == SessionLog.id)
        .filter(ExerciseLog.id == id, SessionLog.user_id == user.id)
        .first()
    )
    if log is None:
        return {"error": "Exercise log not found"}, 404
    db.session.delete(log)
    db.session.commit()
    return "", 204


def register_routes(app):
    app.add_url_rule(
        "/api/sessions",
        endpoint="make_session",
        view_func=make_session,
        methods=["POST"],
    )
    app.add_url_rule(
        "/api/sessions",
        endpoint="get_sessions",
        view_func=get_sessions,
        methods=["GET"],
    )
    app.add_url_rule(
        "/api/sessions/<int:id>",
        endpoint="get_session",
        view_func=get_session,
        methods=["GET"],
    )
    app.add_url_rule(
        "/api/sessions/<int:id>",
        endpoint="delete_session",
        view_func=delete_session,
        methods=["DELETE"],
    )
    app.add_url_rule(
        "/api/calendar",
        endpoint="get_calendar_activity",
        view_func=get_calendar_activity,
        methods=["GET"],
    )
    app.add_url_rule(
        "/api/sessions",
        endpoint="delete_sessions",
        view_func=delete_sessions,
        methods=["DELETE"],
    )
    app.add_url_rule(
        "/api/exercise-logs",
        endpoint="make_exercise_log",
        view_func=make_exercise_log,
        methods=["POST"],
    )
    app.add_url_rule(
        "/api/exercise-logs",
        endpoint="get_exercise_logs",
        view_func=get_exercise_logs,
        methods=["GET"],
    )
    app.add_url_rule(
        "/api/exercise-logs/<int:id>",
        endpoint="get_exercise_log",
        view_func=get_exercise_log,
        methods=["GET"],
    )
    app.add_url_rule(
        "/api/exercise-logs/<int:id>",
        endpoint="edit_exercise_log",
        view_func=edit_exercise_log,
        methods=["PATCH"],
    )
    app.add_url_rule(
        "/api/exercise-logs/<int:id>",
        endpoint="delete_exercise_log",
        view_func=delete_exercise_log,
        methods=["DELETE"],
    )
