from flask import request

from database import db
from models import User
from services.users import get_current_user


def delete_user(user_id):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication required"}, 401
    if user.role != "admin":
        return {"error": "Forbidden"}, 403

    if user_id is None:
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or type(data.get("id")) is not int:
            return {"error": "A valid user ID is required"}, 400
        user_id = data["id"]

    db_user = db.session.get(User, user_id)
    if db_user is None:
        return {"error": "User not found"}, 404

    db.session.delete(db_user)
    db.session.commit()
    return "", 204


def register_routes(app):
    app.add_url_rule(
        "/api/users/<int:user_id>",
        endpoint="delete_user",
        view_func=delete_user,
        methods=["DELETE"],
    )
    app.add_url_rule(
        "/api/admin/delete",
        endpoint="delete_user",
        view_func=delete_user,
        methods=["DELETE"],
        defaults={"user_id": None},
    )
