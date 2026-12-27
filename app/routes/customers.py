from flask import Blueprint, g, jsonify, request

from ..security import login_required
from ..services import customers
from ..validation import json_body

bp = Blueprint("customers", __name__, url_prefix="/api/customers")


@bp.get("")
@login_required
def index():
    return jsonify(customers=customers.search(g.user["id"], request.args.get("q", "")))


@bp.post("")
@login_required
def create():
    return jsonify(customer=customers.create(g.user["id"], json_body())), 201


@bp.get("/<int:customer_id>")
@login_required
def show(customer_id):
    return jsonify(customer=customers.get(g.user["id"], customer_id))


@bp.put("/<int:customer_id>")
@login_required
def update(customer_id):
    return jsonify(customer=customers.update(g.user["id"], customer_id, json_body()))


@bp.delete("/<int:customer_id>")
@login_required
def delete(customer_id):
    customers.delete(g.user["id"], customer_id)
    return "", 204
