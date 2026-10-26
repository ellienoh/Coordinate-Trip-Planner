"""Organization routes."""

from flask import Blueprint, g, jsonify, request
from sqlalchemy import insert

from auth_utils import login_required, membership_required, owner_required
from extensions import db
from models.organization import ROLE_OWNER, Organization, member_association_table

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
        return jsonify(error="Title cannot be empty"), 400
    if not about:
        return jsonify(error="About section cannot be empty"), 400
    if org_type is not None and org_type not in VALID_ORG_TYPES:
        return jsonify(error=_INVALID_TYPE_MSG), 400

    organization = Organization(
        title=title,
        about=about,
        owner_id=user_id,
        org_type=org_type,
    )
    db.session.add(organization)
    db.session.flush()  # Flush to get the organization ID before committing
    db.session.execute(
        insert(member_association_table).values(
            user_id=user_id, organization_id=organization.id, role=ROLE_OWNER
        )
    )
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
    user = g.current_user

    def serialize(t):
        return dict(
            id=t.id,
            title=t.title,
            about=t.about,
            owner_id=t.owner_id,
            is_archived=t.is_archived,
            organizers=[{"id": o.id, "username": o.username} for o in t.organizers],
            members=[{"id": m.id, "username": m.username} for m in t.members],
            org_type=t.org_type,
        )

    orgs = {o.id: o for o in user.owned_organizations}
    orgs.update({o.id: o for o in user.memberships})
    ordered_orgs = sorted(orgs.values(), key=lambda o: o.title.lower())

    return jsonify(
        active=[serialize(o) for o in ordered_orgs if not o.is_archived],
        archived=[serialize(o) for o in ordered_orgs if o.is_archived],
    ), 200


@organizations_bp.get("/<int:org_id>")
@login_required
@membership_required
def get_organization(org_id: int):
    organization = db.session.get(Organization, org_id)

    if not organization:
        return jsonify(error="Organization not found"), 404

    return jsonify(
        id=organization.id,
        title=organization.title,
        about=organization.about,
        owner_id=organization.owner_id,
        is_archived=organization.is_archived,
        org_type=organization.org_type,
        owner={"id": organization.owner.id, "username": organization.owner.username},
        organizers=[
            {"id": o.id, "username": o.username} for o in organization.organizers
        ],
        members=[{"id": m.id, "username": m.username} for m in organization.members],
    ), 200


@organizations_bp.post("/<int:org_id>")
@login_required
@owner_required
def update_organization(org_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    if g.current_user.id != organization.owner_id:
        return jsonify(error="Permission denied"), 403

    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    about = data.get("about", "").strip()

    if not title:
        return jsonify(error="Title cannot be empty"), 400
    if not about:
        return jsonify(error="About section cannot be empty"), 400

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
@owner_required
def delete_organization(org_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    if g.current_user.id != organization.owner_id:
        return jsonify(error="Permission denied"), 403

    db.session.delete(organization)
    db.session.commit()

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/archive")
@login_required
@owner_required
def toggle_archive_organization(org_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    if g.current_user.id != organization.owner_id:
        return jsonify(error="Permission denied"), 403

    organization.is_archived = not organization.is_archived
    db.session.commit()

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/join")
@login_required
def join_organization(org_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    user_id = g.current_user.id
    if user_id == organization.owner_id:
        return jsonify(error="Owner cannot join their own organization"), 400

    if g.current_user in organization.all_members:
        return jsonify(error="User is already a member of this organization"), 400

    db.session.execute(
        insert(member_association_table).values(
            user_id=user_id, organization_id=organization.id, role="member"
        )
    )
    db.session.commit()

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/leave")
@login_required
@membership_required
def leave_organization(org_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    user_id = g.current_user.id
    if user_id == organization.owner_id:
        return jsonify(error="Owner cannot leave their own organization"), 400

    db.session.execute(
        member_association_table.delete().where(
            (member_association_table.c.user_id == user_id)
            & (member_association_table.c.organization_id == organization.id)
        )
    )
    db.session.commit()

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/promote/<int:user_id>")
@login_required
@owner_required
def promote_to_organizer(org_id, user_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    if user_id == organization.owner_id:
        return jsonify(error="Cannot promote owner to organizer"), 400

    association = db.session.execute(
        member_association_table.select().where(
            (member_association_table.c.user_id == user_id)
            & (member_association_table.c.organization_id == organization.id)
        )
    ).first()

    if not association:
        return jsonify(error="User is not a member of this organization"), 400

    if association.role == "organizer":
        return jsonify(error="User is already an organizer"), 400

    db.session.execute(
        member_association_table.update()
        .where(
            (member_association_table.c.user_id == user_id)
            & (member_association_table.c.organization_id == organization.id)
        )
        .values(role="organizer")
    )
    db.session.commit()

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/demote/<int:user_id>")
@login_required
@owner_required
def demote_to_member(org_id, user_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    if user_id == organization.owner_id:
        return jsonify(error="Cannot demote owner"), 400

    association = db.session.execute(
        member_association_table.select().where(
            (member_association_table.c.user_id == user_id)
            & (member_association_table.c.organization_id == organization.id)
        )
    ).first()

    if not association:
        return jsonify(error="User is not a member of this organization"), 400

    if association.role == "member":
        return jsonify(error="User is already a member"), 400

    db.session.execute(
        member_association_table.update()
        .where(
            (member_association_table.c.user_id == user_id)
            & (member_association_table.c.organization_id == organization.id)
        )
        .values(role="member")
    )
    db.session.commit()

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/transfer/<int:user_id>")
@login_required
@owner_required
def transfer_ownership(org_id, user_id):
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    association = db.session.execute(
        member_association_table.select().where(
            (member_association_table.c.user_id == user_id)
            & (member_association_table.c.organization_id == organization.id)
        )
    ).first()

    if not association:
        return jsonify(error="User is not a member of this organization"), 400

    if user_id == organization.owner_id:
        return jsonify(error="User is already the owner"), 400

    db.session.execute(
        member_association_table.update()
        .where(
            (member_association_table.c.user_id == organization.owner_id)
            & (member_association_table.c.organization_id == organization.id)
        )
        .values(role="organizer")
    )
    db.session.execute(
        member_association_table.update()
        .where(
            (member_association_table.c.user_id == user_id)
            & (member_association_table.c.organization_id == organization.id)
        )
        .values(role="owner")
    )
    organization.owner_id = user_id
    db.session.commit()
    return jsonify(success=True), 200
