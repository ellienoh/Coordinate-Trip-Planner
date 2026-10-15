"""Organization routes."""

from flask import Blueprint, g, jsonify, request
from sqlalchemy import select

from auth_utils import login_required
from extensions import db
from models import Organization

organizations_bp = Blueprint("organizations", __name__, url_prefix="/api/orgs")

VALID_ORG_TYPES = {"Family", "Travel agency", "School", "Club"}
_INVALID_TYPE_MSG = "Invalid org_type. Must be Family, Travel agency, School, or Club."


@organizations_bp.post("")
@login_required
def create_organization():
    """Create a new organization."""
    user_id = g.current_user.id

    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    about = data.get("about", "").strip()
    org_type_raw = data.get("org_type")
    org_type = org_type_raw.strip() if isinstance(org_type_raw, str) else None

    if not title:
        return jsonify(error="Title cannot be empty."), 400
    if not about:
        return jsonify(error="About section cannot be empty."), 400
    if org_type is not None and org_type not in VALID_ORG_TYPES:
        return jsonify(error=_INVALID_TYPE_MSG), 400

    organization = Organization(
        title=title,
        about=about,
        owner_id=user_id,
        org_type=org_type,
    )
    db.session.add(organization)
    db.session.commit()
    return jsonify(
        id=organization.id,
        title=organization.title,
        about=organization.about,
        owner_id=organization.owner_id,
        is_archived=organization.is_archived,
        org_type=organization.org_type,
    ), 201


@organizations_bp.get("")
@login_required
def list_my_organizations():
    """List all organizations for the logged-in user."""
    user_id = g.current_user.id

    def serialize(t):
        return dict(
            id=t.id,
            title=t.title,
            about=t.about,
            owner_id=t.owner_id,
            is_archived=t.is_archived,
            org_type=t.org_type,
        )

    def fetch(archived):
        rows = db.session.execute(
            select(Organization)
            .where(
                Organization.owner_id == user_id, Organization.is_archived.is_(archived)
            )
            .order_by(Organization.title.asc())
        ).scalars()
        return [serialize(t) for t in rows]

    return jsonify(active=fetch(False), archived=fetch(True)), 200


@organizations_bp.get("/<int:org_id>")
@login_required
def get_organization(org_id: int):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found."), 404

    # user_id = g.current_user.id
    # if not user_id:
    #     return jsonify(error="Authentication required."), 401
    # if user_id != organization.owner_id:
    #     return jsonify(error="Permission denied."), 403
    if g.current_user.id != organization.owner_id:
        return jsonify(error="Permission denied."), 403

    return jsonify(
        id=organization.id,
        title=organization.title,
        about=organization.about,
        owner_id=organization.owner_id,
        is_archived=organization.is_archived,
        org_type=organization.org_type,
    ), 200


@organizations_bp.post("/<int:org_id>")
@login_required
def update_organization(org_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found."), 404

    # user_id = session.get("user_id")
    # if not user_id:
    #     return jsonify(error="Authentication required."), 401
    # if user_id != organization.owner_id:
    #     return jsonify(error="Permission denied."), 403

    if g.current_user.id != organization.owner_id:
        return jsonify(error="Permission denied."), 403

    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    about = data.get("about", "").strip()

    if not title:
        return jsonify(error="Title cannot be empty."), 400
    if not about:
        return jsonify(error="About section cannot be empty."), 400

    if "org_type" in data:
        org_type_raw = data["org_type"]
        org_type = org_type_raw.strip() if isinstance(org_type_raw, str) else None
        if org_type is not None and org_type not in VALID_ORG_TYPES:
            return jsonify(error=_INVALID_TYPE_MSG), 400
        organization.org_type = org_type

    organization.title = title
    organization.about = about

    db.session.commit()

    return jsonify(
        id=organization.id,
        title=organization.title,
        about=organization.about,
        owner_id=organization.owner_id,
        is_archived=organization.is_archived,
        org_type=organization.org_type,
    ), 200


@organizations_bp.delete("/<int:org_id>")
@login_required
def delete_organization(org_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found."), 404

    if g.current_user.id != organization.owner_id:
        return jsonify(error="Permission denied."), 403

    db.session.delete(organization)
    db.session.commit()

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/archive")
@login_required
def toggle_archive_organization(org_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found."), 404

    # user_id = session.get("user_id")
    # if not user_id:
    #     return jsonify(error="Authentication required."), 401
    # if user_id != organization.owner_id:
    #     return jsonify(error="Permission denied."), 403

    if g.current_user.id != organization.owner_id:
        return jsonify(error="Permission denied."), 403

    organization.is_archived = not organization.is_archived
    db.session.commit()

    return jsonify(success=True), 200
