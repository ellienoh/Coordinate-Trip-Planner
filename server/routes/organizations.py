"""Organization routes."""

from flask import Blueprint, jsonify, request, session
from sqlalchemy import select

from extensions import db
from models.organization import Organization

organizations_bp = Blueprint("organizations", __name__, url_prefix="/api/orgs")


@organizations_bp.post("")
def create_organization():
    """Create a new organization."""
    user_id = session.get("user_id")
    if user_id is None:
        return {"error": "Unauthorized"}, 401

    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    about = data.get("about", "").strip()

    if not title:
        return jsonify(error="Title cannot be empty."), 400
    if not about:
        return jsonify(error="About section cannot be empty."), 400

    organization = Organization(
        title=title,
        about=about,
        owner_id=user_id,
    )
    db.session.add(organization)
    db.session.commit()
    return jsonify(
        id=organization.id,
        title=organization.title,
        about=organization.about,
        owner_id=organization.owner_id,
        is_archived=organization.is_archived,
    ), 201


<<<<<<< HEAD
@organizations_bp.get("")
def list_my_organizations():
    """List all organizations for the logged-in user."""
    user_id = session.get("user_id")
    if user_id is None:
        return jsonify(error="Authentication required."), 401

    def serialize(t):
        return dict(
            id=t.id,
            title=t.title,
            about=t.about,
            owner_id=t.owner_id,
            is_archived=t.is_archived,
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


=======
>>>>>>> 7c06df5 (17: Create frontend & backend for creating/editing organizations)
@organizations_bp.get("/<int:org_id>")
def get_organization(org_id: int):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found."), 404

    user_id = session.get("user_id")
    if not user_id:
        return jsonify(error="Authentication required."), 401
    if user_id != organization.owner_id:
        return jsonify(error="Permission denied."), 403

    return jsonify(
        id=organization.id,
        title=organization.title,
        about=organization.about,
        owner_id=organization.owner_id,
        is_archived=organization.is_archived,
    ), 200


@organizations_bp.post("/<int:org_id>")
def update_organization(org_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found."), 404

    user_id = session.get("user_id")
    if not user_id:
        return jsonify(error="Authentication required."), 401
    if user_id != organization.owner_id:
        return jsonify(error="Permission denied."), 403

    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    about = data.get("about", "").strip()

    if not title:
        return jsonify(error="Title cannot be empty."), 400
    if not about:
        return jsonify(error="About section cannot be empty."), 400

    organization.title = title
    organization.about = about

    db.session.commit()

    return jsonify(
        id=organization.id,
        title=organization.title,
        about=organization.about,
        owner_id=organization.owner_id,
        is_archived=organization.is_archived,
    ), 200
<<<<<<< HEAD


@organizations_bp.post("/<int:org_id>/archive")
def toggle_archive_organization(org_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found."), 404

    user_id = session.get("user_id")
    if not user_id:
        return jsonify(error="Authentication required."), 401
    if user_id != organization.owner_id:
        return jsonify(error="Permission denied."), 403

    organization.is_archived = not organization.is_archived
    db.session.commit()

    return jsonify(success=True), 200
=======
>>>>>>> 7c06df5 (17: Create frontend & backend for creating/editing organizations)
