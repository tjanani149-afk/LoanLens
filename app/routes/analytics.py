from flask import Blueprint, g, jsonify

from ..security import login_required
from ..services import analytics

bp = Blueprint("analytics", __name__, url_prefix="/api")


@bp.get("/dashboard")
@login_required
def dashboard():
    return jsonify(analytics.dashboard(g.user["id"]))
