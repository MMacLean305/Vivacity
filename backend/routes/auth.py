import requests
from firebase_admin import auth
from flask import redirect, render_template, request, session

from config import FIREBASE_API_KEY
from database import db
from models import User
from services.users import get_current_user


def register():
    data = request.get_json()

    try:
        firebase_user = auth.create_user(email=data["email"], password=data["password"])
        user = User(
            firebase_uid=firebase_user.uid,
            username=data["username"],
            email=data["email"],
            role="member",
        )
        db.session.add(user)
        db.session.commit()
        return {"uid": firebase_user.uid}, 201
    except Exception as e:
        db.session.rollback()

        if "firebase_user" in locals():
            auth.delete_user(firebase_user.uid)

        print("Registration Error: ", e)
        return {"error": "Registration failed"}, 400


def login():
    if request.method == "GET":
        return render_template("login.html")

    data = request.get_json()

    user = User.query.filter_by(username=data["username"]).first()
    if not user:
        return {"error": "Invalid username or password"}, 401

    firebase_auth_url = (
        f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword"
        f"?key={FIREBASE_API_KEY}"
    )
    payload = {
        "email": user.email,
        "password": data["password"],
        "returnSecureToken": True,
    }

    try:
        response = requests.post(firebase_auth_url, json=payload)
        response_data = response.json()

        if response.status_code == 200:
            session["user_id"] = response_data["localId"]
            return {"message": "Login successful"}, 200
        else:
            print("Login Error: ", response_data)
            return {"error": "Login failed"}, 401

    except:
        return {"error": "Invalid credentials"}, 401


def logout():
    session.pop("user_id", None)
    return {"message": "User logged out"}, 200


def signup():
    return render_template("signup.html")


def get_me():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    return {"username": user.username, "email": user.email}, 200


def register_routes(app):
    app.add_url_rule(
        "/api/auth/register",
        endpoint="register",
        view_func=register,
        methods=["POST"],
    )
    app.add_url_rule(
        "/register",
        endpoint="register",
        view_func=register,
        methods=["POST"],
    )
    app.add_url_rule(
        "/api/auth/login",
        endpoint="login",
        view_func=login,
        methods=["POST"],
    )
    app.add_url_rule(
        "/login",
        endpoint="login",
        view_func=login,
        methods=["GET", "POST"],
    )
    app.add_url_rule(
        "/api/auth/logout",
        endpoint="logout",
        view_func=logout,
        methods=["POST"],
    )
    app.add_url_rule(
        "/logout",
        endpoint="logout",
        view_func=logout,
        methods=["POST"],
    )
    app.add_url_rule("/signup", endpoint="signup", view_func=signup)
    app.add_url_rule("/api/me", endpoint="get_me", view_func=get_me)
