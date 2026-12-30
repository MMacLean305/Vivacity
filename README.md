# Vivacity

Vivacity is a web-based workout and nutrition tracker built with Flask. Users can create accounts, start workout sessions, record exercises with sets and repetitions, and track meals and macronutrients by day.

## Features

- User registration and login with Firebase Authentication
- Session-based workout logging
- Exercise search and workout history
- Food search through the USDA FoodData Central API
- Daily food logs with calories, protein, fat, and carbohydrates
- Home summary, activity calendar, workout, meal, and settings screens
- Saved theme, contrast, measurement units, and time format
- CSV and JSON exports, plus an option to clear tracking history without deleting the account
- Editable and deletable workout and food entries
- SQLite persistence through Flask-SQLAlchemy
- Admin role support

## Technology Stack

- **Backend:** Python, Flask
- **Database:** SQLite, Flask-SQLAlchemy
- **Authentication:** Firebase Admin SDK and Firebase Identity Toolkit
- **Food data:** USDA FoodData Central API
- **Frontend:** HTML, CSS, JavaScript

## Project Structure

```text
Vivacity/
├── backend/
│   ├── app.py                  # Flask app setup and route registration
│   ├── config.py               # Environment configuration and project paths
│   ├── error_handlers.py       # Shared Flask error handlers
│   ├── database.py             # SQLAlchemy database instance
│   ├── models/                 # User, exercise, session, and food models
│   ├── routes/                 # Page, auth, workout, food, and admin routes
│   ├── services/               # Shared user and food lookup logic
│   ├── seeding/                # Exercise database seed script
│   ├── data/exercises.csv      # Exercise seed data
│   └── requirements.txt        # Python dependencies
├── frontend/
│   ├── templates/              # Shared layout, app pages, and settings sections
│   └── static/                 # Styles, JavaScript, and images
└── tests/                      # pytest fixtures and application tests
```

## Prerequisites

- Python 3.10 or newer
- A [Firebase project](https://console.firebase.google.com/) with Email/Password sign-in enabled, a web API key, and a service account key
- A [USDA FoodData Central API key](https://fdc.nal.usda.gov/api-key-signup.html) for food search

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/MMacLean305/Vivacity.git
cd Vivacity
```

### 2. Create and activate a virtual environment

**Windows:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
```

### 4. Configure authentication and food search

In Firebase Console, enable **Authentication > Sign-in method > Email/Password**. Copy the web API key from **Project settings > General** for use below.

Download a service account key from **Firebase Console > Project settings > Service accounts**. Save it in the repository root as `serviceAccountKey.json`, or set `FIREBASE_CREDENTIALS_PATH` to its path. Relative paths are resolved from the repository root; absolute paths are also supported.

Create a `.env` file in the repository root and replace the example values. If you already have a `backend/.env` file, update it instead: the app looks there first.

```dotenv
FLASK_SECRET_KEY=replace-with-a-long-random-secret
FIREBASE_CREDENTIALS_PATH=serviceAccountKey.json
FIREBASE_API_KEY=your-firebase-web-api-key
USDA_API_KEY=your-usda-api-key
```

The service account key and `.env` file are excluded by `.gitignore` and must not be committed.

### 5. Seed the exercise catalog

From the repository root:

```bash
cd backend
python -m seeding.seed_exercises
```

The script creates missing tables and imports exercises from `backend/data/exercises.csv`. You can run it again; it skips exercises already in the database by name.

### 6. Start the application

From the `backend` directory:

```bash
python app.py
```

Open [Vivacity](http://127.0.0.1:5000) and create an account. To check the exercise import, open **Workout** and search for `bench`.

## Environment Variables

| Variable | Required | Description |
|---|---:|---|
| `FLASK_SECRET_KEY` | Yes | Secret key used to sign Flask session cookies |
| `FIREBASE_CREDENTIALS_PATH` | No | Defaults to `serviceAccountKey.json` in the repository root |
| `FIREBASE_API_KEY` | Yes | Firebase web API key used for password sign-in |
| `USDA_API_KEY` | For food search | USDA FoodData Central API key |
| `DATABASE_URL` | No | SQLAlchemy connection URL. Defaults to `sqlite:///vivacity.db`, stored in `backend/instance/` |

## API Overview

For requests that change data, send the token from the page's `csrf-token` meta tag in the `X-CSRFToken` header.

| Area | Methods | Example route |
|---|---|---|
| Authentication | `POST` | `/api/auth/login`, `/api/auth/register`, `/api/auth/logout` |
| Current user | `GET` | `/api/me` |
| Workout sessions | `GET`, `POST`, `DELETE` | `/api/sessions`, `/api/sessions/<id>` |
| Calendar activity | `GET` | `/api/calendar?month=YYYY-MM` |
| Exercise logs | `GET`, `POST`, `PATCH`, `DELETE` | `/api/exercise-logs`, `/api/exercise-logs/<id>` |
| Food logs | `GET`, `POST`, `PATCH`, `DELETE` | `/api/food-logs`, `/api/food-logs/<id>` |
| Exercise catalog | `GET` | `/api/exercises?search=bench` |
| USDA food search | `GET` | `/api/foods?search=chicken` |
| Admin user deletion | `DELETE` | `/api/users/<id>` |
| Read or reset preferences | `GET`, `POST` | `GET /api/preferences`, `POST /api/preferences/reset` |
| Update one preference | `PATCH` | `/api/preferences/theme`, `/api/preferences/weight-unit` |

API errors use a consistent `{"error": "..."}` JSON shape, including unknown API routes. Invalid input returns `400`, unauthenticated requests return `401`, forbidden actions return `403`, missing resources return `404`, and unsupported content types return `415`. Item `PATCH` and `DELETE` requests use the resource ID in the URL; successful item deletions return `204 No Content`. The previous `/login`, `/register`, and `/logout` routes, body-ID food-log routes, and `/api/admin/delete` remain available for compatibility.

## Application Pages

| Page | Route |
|---|---|
| Landing | `/` |
| Sign in or create an account | `/login`, `/signup` |
| Home | `/dashboard` |
| Calendar | `/calendar` |
| Workout | `/workout` |
| Meal | `/meal` |
| Settings | `/settings` |
| Settings sections | `/settings/profile`, `/settings/account`, `/settings/appearance`, `/settings/preferences`, `/settings/data` |

### Settings

Sign in to manage your settings:

- **Appearance:** Choose a light, dark, or system theme and normal or high contrast.
- **Preferences:** Set weight, distance, and energy units and choose a 12- or 24-hour clock.
- **Data:** Download workout or nutrition history as CSV, or export both histories, your profile, and saved preferences as JSON.

**Clearing data is permanent.** Typing `DELETE` and confirming removes workouts, exercise logs, and meals and resets preferences. Your account and sign-in details remain intact.

## Admin Users

An existing user can be promoted to the `admin` role from the `backend` directory:

```bash
python admin.py example_username
```

Replace `example_username` with the user's actual username. Only authenticated users with the `admin` role can use the delete-user endpoint.

## Automated Tests

Install the development dependencies and run the test suite from the repository root:

```bash
python -m pip install -r backend/requirements-dev.txt
python -m pytest tests
```

The tests use an isolated in-memory SQLite database and mock Firebase authentication and external HTTP requests. You don't need live credentials or a seeded database to run them.

## Team

- Matthew MacLean - Backend, Fullstack
- Ashwin Guda - Fullstack
- Austin Taylor - Frontend
