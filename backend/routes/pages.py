from flask import flash, redirect, render_template, request, url_for
from sqlalchemy.exc import SQLAlchemyError

from database import db
from models import FoodLog, Preferences
from .workouts import clear_workouts
from services.users import get_current_user


SETTINGS_SECTIONS = {
    "profile": "Profile",
    "account": "Account",
    "appearance": "Appearance",
    "preferences": "Preferences",
    "data": "Data",
}


def render_app_page(template, active_page, **context):
    user = get_current_user()
    if user is None:
        return redirect("/login")
    preferences = Preferences.query.filter_by(user_id=user.id).first()
    return render_template(
        template,
        active_page=active_page,
        theme=preferences.theme if preferences else "system",
        contrast=preferences.contrast if preferences else "normal",
        **context,
    )


def landing():
    return render_template("landing.html")


def dashboard():
    return render_app_page("dashboard.html", "home")


def calendar_page():
    return render_app_page("calendar.html", "calendar")


def workout_page():
    return render_app_page("workout.html", "workout")


def meal_page():
    return render_app_page("meal.html", "meal")


def settings_page():
    return render_app_page(
        "settings.html",
        "settings",
        active_section="preferences",
        section_title=SETTINGS_SECTIONS["preferences"],
    )


def settings_section(section):
    return render_app_page(
        "settings.html",
        "settings",
        active_section=section,
        section_title=SETTINGS_SECTIONS[section],
    )


def delete_my_data():
    user = get_current_user()
    if user is None:
        return redirect("/login")
    if request.form.get("confirmation") != "DELETE":
        return {"error": "Type DELETE to confirm"}, 400

    try:
        clear_workouts(user.id)
        FoodLog.query.filter_by(user_id=user.id).delete()
        Preferences.query.filter_by(user_id=user.id).delete()
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash("Could not delete your data. Please try again.", "data")
    else:
        flash("Workout and meal history deleted. Preferences reset to defaults.", "data")
    return redirect(url_for("settings_section", section="data"), code=303)


def create_page():
    if get_current_user() is None:
        return redirect("/login")
    if request.args.get("date"):
        return redirect(url_for("meal_page", date=request.args["date"]))
    return redirect(url_for("workout_page"))


def register_routes(app):
    app.add_url_rule("/", endpoint="landing", view_func=landing)
    app.add_url_rule("/dashboard", endpoint="dashboard", view_func=dashboard)
    app.add_url_rule("/calendar", endpoint="calendar_page", view_func=calendar_page)
    app.add_url_rule("/workout", endpoint="workout_page", view_func=workout_page)
    app.add_url_rule("/meal", endpoint="meal_page", view_func=meal_page)
    app.add_url_rule("/settings", endpoint="settings_page", view_func=settings_page)
    app.add_url_rule("/settings/data/delete", view_func=delete_my_data, methods=["POST"])
    app.add_url_rule(
        "/settings/<any(profile,account,appearance,preferences,data):section>",
        endpoint="settings_section",
        view_func=settings_section,
    )
    app.add_url_rule("/create", endpoint="create_page", view_func=create_page)
