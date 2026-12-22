from flask import request
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException


def register_error_handlers(app):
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
