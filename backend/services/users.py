from flask import session

from models import User


def get_current_user():
    firebase_uid = session.get("user_id")
    if firebase_uid is None:
        return None
    return User.query.filter_by(firebase_uid=firebase_uid).first()
