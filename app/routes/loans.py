"""Loan and repayment endpoints."""
from flask import Blueprint, g, jsonify, request

from ..security import login_required
from ..services import loans, repayments
from ..validation import json_body

bp = Blueprint("loans", __name__, url_prefix="/api")


@bp.get("/loans")
@login_required
def index():
    return jsonify(loans=loans.search(
        g.user["id"], request.args.get("q", ""), request.args.get("status", "")))


@bp.post("/loans")
@login_required
def create():
    return jsonify(loan=loans.create(g.user["id"], json_body())), 201


@bp.get("/loans/<int:loan_id>")
@login_required
def show(loan_id):
    loan = loans.get(g.user["id"], loan_id)
    loan["repayments"] = repayments.history(loan_id)  # ownership checked above
    return jsonify(loan=loan)


@bp.put("/loans/<int:loan_id>")
@login_required
def update(loan_id):
    return jsonify(loan=loans.update(g.user["id"], loan_id, json_body()))


@bp.patch("/loans/<int:loan_id>/status")
@login_required
def set_status(loan_id):
    return jsonify(loan=loans.set_status(g.user["id"], loan_id, json_body()))


@bp.delete("/loans/<int:loan_id>")
@login_required
def delete(loan_id):
    loans.delete(g.user["id"], loan_id)
    return "", 204


@bp.post("/loans/<int:loan_id>/repayments")
@login_required
def add_repayment(loan_id):
    repayment, loan = repayments.record(g.user["id"], loan_id, json_body())
    return jsonify(repayment=repayment, loan=loan), 201


@bp.delete("/repayments/<int:repayment_id>")
@login_required
def delete_repayment(repayment_id):
    return jsonify(loan=repayments.delete(g.user["id"], repayment_id))
