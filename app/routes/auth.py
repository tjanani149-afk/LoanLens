from flask import Blueprint, g, jsonify, session

from ..security import csrf_token, login_required
from ..services import users
from ..validation import json_body

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def start_session(user):
    session.clear()  # prevents session fixation
    session.permanent = True
    session["user_id"] = user["id"]
    return {"user": user, "csrf_token": csrf_token()}


@bp.get("/csrf")
def get_csrf():
    return jsonify(csrf_token=csrf_token())


@bp.post("/register")
def register():
    return jsonify(start_session(users.register(json_body()))), 201


@bp.post("/login")
def login():
    return jsonify(start_session(users.authenticate(json_body())))


@bp.post("/logout")
@login_required
def logout():
    session.clear()
    return jsonify(csrf_token=csrf_token())


@bp.get("/me")
@login_required
def me():
    return jsonify(user=g.user, csrf_token=csrf_token())
