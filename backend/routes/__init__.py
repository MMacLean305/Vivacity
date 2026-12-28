from . import admin, auth, exercises, exports, foods, pages, preferences, workouts


def register_routes(app):
    pages.register_routes(app)
    auth.register_routes(app)
    exercises.register_routes(app)
    workouts.register_routes(app)
    foods.register_routes(app)
    admin.register_routes(app)
    preferences.register_routes(app)
    exports.register_routes(app)
