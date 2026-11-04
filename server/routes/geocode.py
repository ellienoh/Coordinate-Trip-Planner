"""Location search for the activity form."""

from flask import Blueprint, jsonify, request

from auth_utils import login_required
from utils.geocoding import search_locations

geocode_bp = Blueprint("geocode", __name__, url_prefix="/api/geocode")


@geocode_bp.get("/search")
@login_required
def search():
    query = (request.args.get("q") or "").strip()
    if not query:
        return jsonify(error="q is required"), 400
    return jsonify(results=search_locations(query))
