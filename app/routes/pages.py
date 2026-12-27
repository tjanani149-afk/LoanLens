"""HTML pages. The data itself is protected by the API."""
from flask import Blueprint, redirect, render_template, session, url_for

bp = Blueprint("pages", __name__)


@bp.get("/")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("pages.login"))
    return render_template("app.html")


@bp.get("/login")
def login():
    return render_template("login.html")
