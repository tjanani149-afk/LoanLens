"""CSRF protection, login requirement and security headers."""
import hmac
import secrets
from functools import wraps

from flask import g, request, session

from .db import get_db
from .errors import ApiError

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        user = user_id and get_db().execute(
            "SELECT id, name, email FROM users WHERE id = %s", (user_id,)
        ).fetchone()
        if not user:
            raise ApiError("Please log in.", 401)
        g.user = user
        return view(*args, **kwargs)

    return wrapped


def register_security(app):
    @app.before_request
    def check_csrf():
        if request.method in SAFE_METHODS:
            return
        sent = request.headers.get("X-CSRFToken", "")
        expected = session.get("csrf_token", "")
        if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
            raise ApiError("Your session token is missing or expired. Reload the page.", 403)

    @app.after_request
    def add_headers(response):
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response
