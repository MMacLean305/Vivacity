import firebase_admin
import math
from firebase_admin import auth, credentials
from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.exceptions import HTTPException
from flask_wtf.csrf import CSRFError, CSRFProtect
from database import db
from models import Exercise, Food, User, SessionLog, ExerciseLog, FoodLog
import requests
import os
from datetime import date, datetime, time, timezone
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def resolve_firebase_credentials_path(configured_path=None):
    configured_path = configured_path or os.getenv("FIREBASE_CREDENTIALS_PATH", "serviceAccountKey.json")
    path = Path(configured_path).expanduser()
    return path if path.is_absolute() else PROJECT_ROOT / path


cred = credentials.Certificate(str(resolve_firebase_credentials_path()))

default_app = firebase_admin.initialize_app(cred)


app = Flask(
    __name__,
    template_folder = "../frontend/templates",
    static_folder = "../frontend/static",
    )
app.secret_key = os.getenv('FLASK_SECRET_KEY')

app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///vivacity.db')
csrf = CSRFProtect(app)
db.init_app(app)

with app.app_context():
    db.create_all()

@app.errorhandler(CSRFError)
def handle_csrf_error(_error):
    return {"error": "CSRF validation failed"}, 400

@app.errorhandler(HTTPException)
def handle_http_error(error):
    if not request.path.startswith("/api/"):
        return error

    status_code = error.code or 500
    messages = {
        400: "Invalid request",
        401: "Authentication required",
        403: "Forbidden",
        404: "Not found",
        405: "Method not allowed",
        415: "Unsupported media type",
    }
    return {"error": messages.get(status_code, "Request failed")}, status_code

FIREBASE_API_KEY = os.getenv('FIREBASE_API_KEY')
USDA_API_KEY = os.getenv('USDA_API_KEY')
USDA_BASE = "https://api.nal.usda.gov/fdc/v1"
SETTINGS_SECTIONS = {
    "profile": "Profile",
    "account": "Account",
    "appearance": "Appearance",
    "data": "Data",
}
#LANDING PAGE#
@app.route('/')
def landing():
    return render_template('landing.html')
#######################################################################

#LOGIN / REGISTER ENDPOINTS#
@app.route('/dashboard')
def dashboard():
    return render_app_page("dashboard.html", "home")

@app.route('/calendar')
def calendar_page():
    return render_app_page("calendar.html", "calendar")

@app.route('/workout')
def workout_page():
    return render_app_page("workout.html", "workout")

@app.route('/meal')
def meal_page():
    return render_app_page("meal.html", "meal")

@app.route('/settings')
def settings_page():
    return render_app_page(
        "settings.html",
        "settings",
        active_section="profile",
        section_title=SETTINGS_SECTIONS["profile"],
    )

@app.route('/settings/<any(profile,account,appearance,data):section>')
def settings_section(section):
    return render_app_page(
        "settings.html",
        "settings",
        active_section=section,
        section_title=SETTINGS_SECTIONS[section],
    )

@app.route('/create')
def create_page():
    if get_current_user() is None:
        return redirect('/login')
    if request.args.get("date"):
        return redirect(url_for("meal_page", date=request.args["date"]))
    return redirect(url_for("workout_page"))

def render_app_page(template, active_page, **context):
    if get_current_user() is None:
        return redirect('/login')
    return render_template(template, active_page=active_page, **context)

@app.route('/api/auth/register', methods=['POST'])
@app.route('/register', methods=['POST'])
def register():

    data = request.get_json()

    try:
        firebase_user = auth.create_user(email=data['email'], password=data['password'])
        user = User(firebase_uid = firebase_user.uid, username = data['username'], email=data['email'], role = 'member')
        db.session.add(user)
        db.session.commit()
        return {'uid': firebase_user.uid}, 201
    except Exception as e:
        db.session.rollback()

        if 'firebase_user' in locals():
            auth.delete_user(firebase_user.uid)
        
        print('Registration Error: ', e)
        return{'error' : 'Registration failed'}, 400

@app.route('/api/auth/login', methods=['POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'GET':
        return render_template('login.html')
    
    data = request.get_json()

    user = User.query.filter_by(username=data['username']).first()
    if not user:
        return {'error': 'Invalid username or password'}, 401

    firebase_auth_url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FIREBASE_API_KEY}"
    payload = {"email": user.email, "password": data['password'], "returnSecureToken": True}

    try:
        response = requests.post(firebase_auth_url, json=payload)
        response_data = response.json()

        if response.status_code == 200:
            session["user_id"] = response_data["localId"]
            return {'message': 'Login successful'}, 200
        else:
            print('Login Error: ', response_data)
            return {'error': 'Login failed'}, 401

    except:
        return {'error': 'Invalid credentials'}, 401

@app.route('/api/auth/logout', methods=['POST'])
@app.route('/logout', methods=['POST'])
def logout():
    session.pop("user_id", None)
    return {'message': 'User logged out'}, 200

@app.route("/signup")
def signup():
    return render_template("signup.html")

@app.route("/api/me", methods=['GET'])
def get_me():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    return {"username": user.username, "email": user.email}, 200
#######################################################################

#EXERCISE ENDPOINTS#
@app.route('/api/exercises', methods = ['GET'])
def get_exercises():
    input_ = request.args.get('search', '')
    exercises = Exercise.query.filter(Exercise.name.ilike(f"%{input_}%")).all()

    res = []
    for e in exercises:
        res.append({
            "id": e.id, "name" : e.name, 'muscle_group': e.muscle_group, "description": e.description})
    return res, 200
#######################################################################

#SESSION ENDPOINTS#
@app.route("/api/sessions", methods = ["POST"])
def make_session():
    firebase_uid = session.get('user_id')
    if firebase_uid is None:
        return {"error": "Authentication error"}, 401

    user = User.query.filter_by(firebase_uid = firebase_uid).first()
    if user is None:
        return {"error": "Invalid user"}, 404
    new_session = SessionLog(user_id = user.id)
    db.session.add(new_session)
    db.session.commit()
    return {'id': new_session.id, 'session_id': new_session.id}, 201

@app.route("/api/sessions", methods = ["GET"])
def get_sessions():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    sessions = SessionLog.query.filter_by(user_id = user.id).order_by(SessionLog.date.desc()).all()
    exercise_counts = dict(
        db.session.query(ExerciseLog.session_id, db.func.count(ExerciseLog.id))
        .join(SessionLog, ExerciseLog.session_id == SessionLog.id)
        .filter(SessionLog.user_id == user.id)
        .group_by(ExerciseLog.session_id)
        .all()
    )
    result = []
    for s in sessions:
        count = exercise_counts.get(s.id, 0)
        result.append({"id" : s.id, "date": s.date.isoformat(), "exercise_count": count})

    return result, 200

@app.route("/api/sessions/<int:id>", methods = ["GET"])
def get_session(id):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    s = SessionLog.query.filter_by(id = id, user_id = user.id).first()
    if s is None:
        return {"error": "Session not found"}, 404
    log = ExerciseLog.query.filter_by(session_id = s.id).all()
    result = { 'id': s.id, 'session_id': s.id, 'date': s.date.isoformat(),'exercises': [{'id': l.id, 'exercise_id': l.exercise_id, 'sets': l.sets, 'reps': l.reps, 'weight': l.weight, 'name': db.session.get(Exercise, l.exercise_id).name} for l in log]}
    return result

@app.route("/api/sessions/<int:id>", methods = ["DELETE"])
def delete_session(id):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    s = SessionLog.query.filter_by(id = id, user_id = user.id).first()
    if s is None:
        return {"error": "Session not found"}, 404
    ExerciseLog.query.filter_by(session_id = s.id).delete()
    db.session.delete(s)
    db.session.commit()
    return "", 204

@app.route("/api/calendar", methods=["GET"])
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

@app.route("/api/sessions", methods = ["DELETE"])
def delete_sessions():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    sessions = SessionLog.query.filter_by(user_id=user.id).all()
    session_ids = [s.id for s in sessions]
    if session_ids:
        ExerciseLog.query.filter(ExerciseLog.session_id.in_(session_ids)).delete(synchronize_session = False)
        SessionLog.query.filter(SessionLog.user_id == user.id).delete(synchronize_session = False)
    db.session.commit()
    return {"message" : "All sessions deleted successfully", "deleted_sessions" : len(session_ids)}, 200

#######################################################################

#EXERCISE LOG ENDPOINTS#
@app.route("/api/exercise-logs", methods = ["POST"])
def make_exercise_log():
    firebase_uid = session.get('user_id')
    if firebase_uid is None:
        return {"error": "Authentication error"}, 401

    data = request.get_json(silent = True)
    if not isinstance(data, dict):
        return {"error": "Invalid JSON"}, 400

    user = User.query.filter_by(firebase_uid = firebase_uid).first()
    if user is None:
        return {"error": "Invalid user"}, 404

    ses = db.session.get(SessionLog, data.get("session_id"))
    if ses is None:
        return {"error" : "Invalid session"}, 404
    if ses.user_id != user.id:
        return {"error" : "Authorization error"}, 403

    ex_id = db.session.get(Exercise, data.get("exercise_id"))
    if ex_id is None:
        return {"error" : "Invalid exercise"}, 404

    reps = data.get("reps")
    if type(reps) != int  or reps <= 0:
        return {"error" : "Invalid rep number"}, 400
    sets = data.get("sets")
    if type(sets) != int or sets <= 0:
        return {"error" : "Invalid set number"}, 400
    weight = data.get("weight")
    if (type(weight) != float and type(weight) != int) or weight < 0:
        return {"error" : "Invalid weight"}, 400

    new_entry = ExerciseLog(session_id = ses.id, exercise_id = ex_id.id, reps = reps, sets = sets, weight = weight)
    db.session.add(new_entry)
    db.session.commit()
    return {'id': new_entry.id, 'exerciselog_id': new_entry.id}, 201

@app.route("/api/exercise-logs", methods = ["GET"])
def get_exercise_logs():
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    log = (ExerciseLog.query.join(SessionLog, ExerciseLog.session_id == SessionLog.id).filter(SessionLog.user_id == user.id).all())
    res = []
    for l in log:
        res.append({"id" : l.id, "session_id" : l.session_id, "exercise_id" : l.exercise_id, "sets" : l.sets, "reps" : l.reps, "weight" : l.weight})
    return res, 200

@app.route("/api/exercise-logs/<int:id>", methods = ["GET"])
def get_exercise_log(id):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401

    log = (ExerciseLog.query.join(SessionLog, ExerciseLog.session_id == SessionLog.id).filter(ExerciseLog.id == id, SessionLog.user_id == user.id).first())
    if log is None:
        return {"error" : "Exercise log not found"}, 404
    res = {"id" : log.id, "session_id" : log.session_id, "exercise_id" : log.exercise_id, "sets" : log.sets, "reps" : log.reps, "weight" : log.weight}
    return res, 200

@app.route("/api/exercise-logs/<int:id>", methods = ["PATCH"])
def edit_exercise_log(id):
    changes = []
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    req = request.get_json(silent = True)
    if not isinstance(req, dict):
        return {"error" : "Improper JSON"}, 400
    log = (ExerciseLog.query.join(SessionLog, ExerciseLog.session_id == SessionLog.id).filter(ExerciseLog.id == id, SessionLog.user_id == user.id).first())
    if log is None:
        return {"error" : "Exercise log not found"}, 404
    if "sets" in req:
        if type(req["sets"]) != int or req["sets"] < 0:
            return {"error" : "Invalid sets entry"}, 400
        changes.append("sets")
    if "weight" in req:
        if type(req["weight"]) not in (int, float) or not math.isfinite(req["weight"]) or req["weight"] < 0:
            return {"error" : "Invalid weight entry"}, 400
        changes.append("weight")
    if "reps" in req:
        if type(req["reps"]) != int or req["reps"] < 0:
            return {"error" : "Invalid reps entry"}, 400
        changes.append("reps")
    if not changes:
        return {"error" : "No valid fields"}, 400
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

@app.route("/api/exercise-logs/<int:id>", methods = ["DELETE"])
def delete_exercise_log(id):
    user = get_current_user()
    if user is None:
        return {"error": "Authentication error"}, 401
    log = (ExerciseLog.query.join(SessionLog, ExerciseLog.session_id == SessionLog.id).filter(ExerciseLog.id == id, SessionLog.user_id == user.id).first())
    if log is None:
        return {"error": "Exercise log not found"}, 404
    db.session.delete(log)
    db.session.commit()
    return "", 204

#######################################################################


def get_current_user():
    fid = session.get('user_id')
    if fid is None:
        return None
    return User.query.filter_by(firebase_uid = fid).first()

def get_food(fdc_id):
    food = Food.query.filter_by(fdcId = fdc_id).first()
    if food:
        return food
    try:
        response = requests.get(f"{USDA_BASE}/food/{fdc_id}", params={"api_key": USDA_API_KEY}, timeout=10)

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

    food = Food(fdcId = fdc_id, name = data.get("description", ""), calories = calories, fats = fats, protein = protein, carbs = carbs)
    db.session.add(food)
    db.session.commit()
    return food

@app.route('/api/food-logs', methods=['GET'])
def get_food_logs():
    user = get_current_user()
    if user is None:
        return {"error" : "Authentication Error"}, 401

    try:
        day = date.fromisoformat(request.args.get("date")) if request.args.get("date") else date.today()
    except ValueError:
        return {"error": "Invalid date"}, 400
    logs = FoodLog.query.filter_by(user_id = user.id, date = day).all()

    res = []
    for log in logs:
        food = db.session.get(Food, log.food_id)
        res.append({"id" : log.id, "food_id" : log.food_id, "food_name" : food.name, "calories" : food.calories, "protein" : food.protein, "fat" : food.fats, "carbs" : food.carbs, "servings" : log.quantity})
    return res, 200

@app.route('/api/food-logs', methods=['POST'])
def make_food_log():
    user = get_current_user()
    if user is None:
        return {"error" : "Authentication Error"}, 401

    data = request.get_json()
    if not isinstance(data, dict):
        return {"error" : "Invalid request data"}, 400

    servings = data.get("servings")
    if type(servings) not in (int, float) or servings <= 0 or not math.isfinite(servings):
        return {"error" : "Invalid servings"}, 400
    
    food = get_food(data.get("fdc_id"))
    if food is None:
        return {"error" : "Invalid food"}, 400

    day = date.today()
    try:
        day = date.fromisoformat(data.get("date")) if data.get("date") else day
    except (ValueError, TypeError):
        return {"error" : "Invalid date"}, 400


    new_entry = FoodLog(user_id = user.id, food_id = food.id, quantity = servings, date = day)
    db.session.add(new_entry)
    db.session.commit()

    return {"id" : new_entry.id, "food_id" : food.id, "food_name" : food.name, "calories" : food.calories, "protein" : food.protein, "fat" : food.fats, "carbs" : food.carbs, "servings" : servings}, 201

@app.route('/api/food-logs/<int:log_id>', methods=['DELETE'])
@app.route('/api/food-logs', methods=['DELETE'], defaults={'log_id': None})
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

@app.route('/api/foods', methods=['GET'])
def search_foods():
    user = get_current_user()
    if user is None:
        return {"error" : "Authentication Error"}, 401

    query = request.args.get("search", "")
    if not query:
        return [], 200
    
    try:
        response = requests.get(f"{USDA_BASE}/foods/search", params={"query": query, "api_key": USDA_API_KEY}, timeout=10)
    except requests.RequestException:
        return {"error":"Food not Found"}, 502
    if response.status_code != 200:
        return {"error":"Food not Found"}, 502

    res =[]
    for food in response.json().get("foods", []):
        cals = 0
        for nutrient in food.get("foodNutrients", []):
            if nutrient.get("nutrientNumber") == "208":
                cals = nutrient.get("value", 0)
                break
        res.append({"fdc_id" : food.get("fdcId"), "name" : food.get("description"), "calories" : cals})
    return res, 200   
    
@app.route('/api/food-logs/<int:log_id>', methods=['PATCH'])
@app.route('/api/food-logs', methods=['PATCH'], defaults={'log_id': None})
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
        return {"error" : "Invalid servings"}, 400

    log.quantity = servings
    db.session.commit()

    food = db.session.get(Food, log.food_id)
    return {"id": log.id, "food_id": food.id, "food_name": food.name, "calories": food.calories, "protein": food.protein, "fat": food.fats, "carbs": food.carbs, "servings": log.quantity}, 200

@app.route('/api/users/<int:user_id>', methods=['DELETE'])
@app.route('/api/admin/delete', methods=['DELETE'], defaults={'user_id': None})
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



if __name__ == '__main__':
    app.run()