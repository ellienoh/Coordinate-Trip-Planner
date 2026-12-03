"""Organization routes."""

from datetime import datetime, timezone

from flask import Blueprint, g, jsonify, request
from sqlalchemy import delete, insert, select

from auth_utils import (
    login_required,
    membership_required,
    organizer_required,
    owner_required,
)
from extensions import db
from models import (
    OrganizationAnnouncement,
    OrganizationInvitation,
    Trip,
    TripAccess,
    TripAvailability,
    TripParticipant,
    TripSuggestion,
    User,
)
from models.organization import (
    ROLE_OWNER,
    Organization,
    member_association_table,
    organization_join_requests_table,
)
from routes.chat import (
    add_member_to_org_chat,
    default_org_chat,
    delete_existing_org_chat,
    remove_member_from_org_chat,
    sync_org_chat_role,
)
from utils.notifications import notify_org_invitation
from utils.permissions import (
    can_manage_trip,
    has_org_trip_access,
    is_org_organizer_owner,
)
from utils.privacy import get_block_message

organizations_bp = Blueprint("organizations", __name__, url_prefix="/api/orgs")

VALID_ORG_TYPES = {"Family", "Travel agency", "School", "Club"}
_INVALID_TYPE_MSG = "Invalid org_type. Must be Family, Travel agency, School, or Club."


def _delete_invitation(org_id, user_id):
    """Remove a user's pending invitation to an organization, if there is one."""
    db.session.execute(
        delete(OrganizationInvitation).where(
            OrganizationInvitation.organization_id == org_id,
            OrganizationInvitation.invitee_id == user_id,
        )
    )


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
    is_public = data.get("is_public", False)
    request_to_join = data.get("request_to_join", False)
    member_limit = data.get("member_limit")
    member_count = 1  # The owner is the only member at the start

    if not title:
        return jsonify(error="Title cannot be empty"), 400
    if not about:
        return jsonify(error="About section cannot be empty"), 400
    if org_type is not None and org_type not in VALID_ORG_TYPES:
        return jsonify(error=_INVALID_TYPE_MSG), 400
    if not member_limit:
        return jsonify(error="Member limit must be provided"), 400
    if member_limit is not None and (member_limit <= 1 or member_limit > 100):
        return jsonify(error="Member limit must between 2 and 100"), 400

    organization = Organization(
        title=title,
        about=about,
        owner_id=user_id,
        is_archived=False,
        org_type=org_type,
        is_public=is_public,
        request_to_join=request_to_join,
        member_limit=member_limit,
        member_count=member_count,
    )
    db.session.add(organization)
    db.session.flush()  # Flush to get the organization ID before committing
    db.session.execute(
        insert(member_association_table).values(
            user_id=user_id, organization_id=organization.id, role=ROLE_OWNER
        )
    )
    db.session.commit()

    default_org_chat(organization)

    return jsonify(
        id=organization.id,
        title=organization.title,
        about=organization.about,
        owner_id=organization.owner_id,
        is_archived=organization.is_archived,
        org_type=organization.org_type,
        is_public=organization.is_public,
        request_to_join=organization.request_to_join,
        member_limit=organization.member_limit,
        member_count=organization.member_count,
    ), 201


@organizations_bp.get("/owned_orgs")
@login_required
def list_owned_organizations():
    """List all organizations for the logged-in user."""
    user = g.current_user

    def serialize(t):
        return dict(
            id=t.id,
            title=t.title,
            about=t.about,
            owner_id=t.owner_id,
            is_archived=t.is_archived,
            is_public=t.is_public,
            request_to_join=t.request_to_join,
            member_limit=t.member_limit,
            member_count=t.member_count,
            organizers=[{"id": o.id, "username": o.username} for o in t.organizers],
            members=[{"id": m.id, "username": m.username} for m in t.members],
            join_requests=[
                {"id": r.id, "username": r.username} for r in t.join_requests
            ],
            org_type=t.org_type,
        )

    orgs = {o.id: o for o in user.owned_organizations}
    ordered_orgs = sorted(orgs.values(), key=lambda o: o.title.lower())

    return jsonify(
        active=[serialize(o) for o in ordered_orgs if not o.is_archived],
        archived=[serialize(o) for o in ordered_orgs if o.is_archived],
    ), 200


@organizations_bp.get("/member_orgs")
@login_required
def list_member_organizations():
    """List all organizations where the logged-in user is a member."""
    user = g.current_user

    def serialize(t):
        return dict(
            id=t.id,
            title=t.title,
            about=t.about,
            owner_id=t.owner_id,
            is_archived=t.is_archived,
            is_public=t.is_public,
            request_to_join=t.request_to_join,
            member_limit=t.member_limit,
            member_count=t.member_count,
            organizers=[{"id": o.id, "username": o.username} for o in t.organizers],
            members=[{"id": m.id, "username": m.username} for m in t.members],
            join_requests=[
                {"id": r.id, "username": r.username} for r in t.join_requests
            ],
            org_type=t.org_type,
        )

    orgs = {o.id: o for o in user.memberships}
    ordered_orgs = sorted(orgs.values(), key=lambda o: o.title.lower())

    return jsonify(
        active=[serialize(o) for o in ordered_orgs if not o.is_archived],
        archived=[serialize(o) for o in ordered_orgs if o.is_archived],
    ), 200


@organizations_bp.get("/public_orgs")
@login_required
def list_public_organizations():
    """List public organizations. An optional ?q= filters them by name."""
    query = Organization.query.filter_by(is_public=True, is_archived=False)

    search = (request.args.get("q") or "").strip()
    if search:
        # Escape LIKE wildcards so "50%" or "a_b" are searched as plain text
        escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        query = query.filter(Organization.title.ilike(f"%{escaped}%", escape="\\"))

    orgs = query.order_by(Organization.title, Organization.id).all()
    return jsonify(
        [
            {
                "id": o.id,
                "title": o.title,
                "about": o.about,
                "owner_id": o.owner_id,
                "is_archived": o.is_archived,
                "org_type": o.org_type,
                "is_public": o.is_public,
                "request_to_join": o.request_to_join,
                "member_limit": o.member_limit,
                "member_count": o.member_count,
            }
            for o in orgs
        ]
    ), 200


@organizations_bp.get("/<int:org_id>")
@login_required
@membership_required
def get_organization(org_id: int):
    """Get details of a specific organization."""
    organization = db.session.get(Organization, org_id)

    return jsonify(
        id=organization.id,
        title=organization.title,
        about=organization.about,
        owner_id=organization.owner_id,
        is_archived=organization.is_archived,
        org_type=organization.org_type,
        is_public=organization.is_public,
        request_to_join=organization.request_to_join,
        member_limit=organization.member_limit,
        member_count=organization.member_count,
        owner={
            "id": organization.owner.id,
            "username": organization.owner.username,
            "display_name": organization.owner.display_name,
            "profile_picture_url": organization.owner.profile_picture_url,
        },
        organizers=[
            {
                "id": o.id,
                "username": o.username,
                "display_name": o.display_name,
                "profile_picture_url": o.profile_picture_url,
            }
            for o in organization.organizers
        ],
        members=[
            {
                "id": m.id,
                "username": m.username,
                "display_name": m.display_name,
                "profile_picture_url": m.profile_picture_url,
            }
            for m in organization.members
        ],
        join_requests=[
            {
                "id": r.id,
                "username": r.username,
                "display_name": r.display_name,
                "profile_picture_url": r.profile_picture_url,
            }
            for r in organization.join_requests
        ],
    ), 200


def _organization_trip_dict(trip: Trip, can_manage: bool) -> dict:
    """Serialize an official organization trip for the organization trips page."""
    return {
        "id": trip.id,
        "title": trip.title,
        "start_date": trip.start_date.isoformat(),
        "end_date": trip.end_date.isoformat(),
        "is_archived": trip.is_archived,
        "is_restricted": trip.is_restricted,
        "owner_id": trip.owner_id,
        "can_manage": can_manage,
    }


def _parse_official_trip_dates(data: dict):
    """Validate the required official-trip fields and return parsed values."""
    title = data.get("title", "")
    start_date_str = data.get("start_date", "")
    end_date_str = data.get("end_date", "")
    if not all(
        isinstance(value, str) and value.strip()
        for value in (
            title,
            start_date_str,
            end_date_str,
        )
    ):
        return None, (
            jsonify(error="name, start_date, and end_date are required"),
            400,
        )
    try:
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    except ValueError:
        return None, (jsonify(error="Invalid date format. Use YYYY-MM-DD."), 400)
    if start_date > end_date:
        return None, (jsonify(error="start_date cannot be after end_date"), 400)
    return {
        "title": title.strip(),
        "start_date": start_date,
        "end_date": end_date,
    }, None


def _get_organization_trip(org_id: int, trip_id: int):
    """Load a trip only when it belongs to the requested organization."""
    return db.session.execute(
        select(Trip).where(Trip.organization_id == org_id, Trip.id == trip_id)
    ).scalar_one_or_none()


def _remove_org_attendance(org_id: int, user_id: int) -> None:
    """Take a user off every trip of an organization, with their trip data."""
    org_trip_ids = select(Trip.id).where(Trip.organization_id == org_id)
    for model in (TripParticipant, TripAvailability, TripSuggestion, TripAccess):
        db.session.execute(
            delete(model).where(
                model.trip_id.in_(org_trip_ids), model.user_id == user_id
            )
        )


def _org_roles(org_id: int) -> dict[int, str]:
    """Map each member's user id to their role (owner, organizer, member)."""
    rows = db.session.execute(
        select(
            member_association_table.c.user_id, member_association_table.c.role
        ).where(member_association_table.c.organization_id == org_id)
    ).all()
    return {user_id: role for user_id, role in rows}


def _trip_with_attendance(
    trip: Trip, can_manage: bool, roles: dict[int, str], user_id: int
) -> dict:
    """Serialize an official trip with the members who joined it."""
    participants = (
        db.session.execute(
            select(TripParticipant).where(TripParticipant.trip_id == trip.id)
        )
        .scalars()
        .all()
    )
    attendees = sorted(
        (
            {
                "id": p.user.id,
                "username": p.user.username,
                "display_name": p.user.display_name,
                "role": roles[p.user_id],
            }
            for p in participants
            if p.user_id in roles
        ),
        key=lambda a: a["display_name"].lower(),
    )
    data = _organization_trip_dict(trip, can_manage)
    data["attendees"] = attendees
    data["is_attending"] = any(a["id"] == user_id for a in attendees)
    data["is_host"] = trip.owner_id == user_id
    return data


@organizations_bp.get("/<int:org_id>/trips")
@login_required
@membership_required
def list_organization_trips(org_id: int):
    """List active and archived official trips for an organization."""
    organization = db.session.get(Organization, org_id)
    can_manage = any(
        member.id == g.current_user.id
        for member in [organization.owner, *organization.organizers]
    )
    user_id = g.current_user.id
    trips = sorted(
        (
            trip
            for trip in organization.trips_shared
            if has_org_trip_access(user_id, trip)
        ),
        key=lambda trip: trip.start_date,
    )
    roles = _org_roles(org_id)
    return jsonify(
        current=[
            _trip_with_attendance(t, can_manage, roles, user_id)
            for t in trips
            if not t.is_archived
        ],
        archived=[
            _trip_with_attendance(t, can_manage, roles, user_id)
            for t in trips
            if t.is_archived
        ],
        can_manage=is_org_organizer_owner(org_id, g.current_user.id),
    ), 200


@organizations_bp.post("/<int:org_id>/trips/<int:trip_id>/join")
@login_required
@membership_required
def join_organization_trip(org_id: int, trip_id: int):
    """Join an official trip so you appear on its attendee list. Members only."""
    trip = _get_organization_trip(org_id, trip_id)
    if trip is None:
        return jsonify(error="Organization trip not found"), 404
    if trip.is_archived:
        return jsonify(error="Archived trips cannot be joined"), 403
    if not has_org_trip_access(g.current_user.id, trip):
        return jsonify(error="You do not have access to this trip"), 403
    if trip.owner_id == g.current_user.id:
        return jsonify(error="You are the host of this trip"), 400
    already_joined = db.session.execute(
        select(TripParticipant).where(
            TripParticipant.trip_id == trip_id,
            TripParticipant.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()
    if already_joined:
        return jsonify(error="You have already joined this trip"), 409
    db.session.add(TripParticipant(trip_id=trip_id, user_id=g.current_user.id))
    db.session.commit()
    return jsonify(success=True), 201


@organizations_bp.post("/<int:org_id>/trips/<int:trip_id>/leave")
@login_required
@membership_required
def leave_organization_trip(org_id: int, trip_id: int):
    """Leave an official trip you joined. Members only."""
    trip = _get_organization_trip(org_id, trip_id)
    if trip is None:
        return jsonify(error="Organization trip not found"), 404
    joined = db.session.execute(
        select(TripParticipant).where(
            TripParticipant.trip_id == trip_id,
            TripParticipant.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()
    if joined is None:
        return jsonify(error="You have not joined this trip"), 400
    for model in (TripParticipant, TripAvailability, TripSuggestion):
        db.session.execute(
            delete(model).where(
                model.trip_id == trip_id, model.user_id == g.current_user.id
            )
        )
    db.session.commit()
    return jsonify(success=True), 200


def _remove_trip_attendance(trip_id: int, user_id: int) -> None:
    """Take one user off one trip, with their availability and suggestions."""
    for model in (TripParticipant, TripAvailability, TripSuggestion):
        db.session.execute(
            delete(model).where(model.trip_id == trip_id, model.user_id == user_id)
        )


def _trip_access_dict(trip: Trip, org_id: int) -> dict:
    """Serialize who can open a trip. Owners and organizers always can."""
    granted = set(
        db.session.execute(
            select(TripAccess.user_id).where(TripAccess.trip_id == trip.id)
        ).scalars()
    )
    roles = _org_roles(org_id)
    members = []
    for member in db.session.get(Organization, org_id).all_members:
        role = roles[member.id]
        members.append(
            {
                "id": member.id,
                "username": member.username,
                "display_name": member.display_name,
                "role": role,
                "has_access": (
                    not trip.is_restricted
                    or role in ("owner", "organizer")
                    or member.id in granted
                ),
            }
        )
    members.sort(key=lambda m: m["display_name"].lower())
    return {"is_restricted": trip.is_restricted, "members": members}


@organizations_bp.get("/<int:org_id>/trips/<int:trip_id>/access")
@login_required
@organizer_required
def get_trip_access(org_id: int, trip_id: int):
    """Show whether a trip is restricted and which members can open it."""
    trip = _get_organization_trip(org_id, trip_id)
    if trip is None:
        return jsonify(error="Organization trip not found"), 404
    return jsonify(_trip_access_dict(trip, org_id)), 200


@organizations_bp.put("/<int:org_id>/trips/<int:trip_id>/access")
@login_required
@organizer_required
def set_trip_restricted(org_id: int, trip_id: int):
    """Turn restriction on or off. Members already on the trip keep access."""
    trip = _get_organization_trip(org_id, trip_id)
    if trip is None:
        return jsonify(error="Organization trip not found"), 404
    if trip.is_archived:
        return jsonify(error="Archived trips cannot be changed"), 403
    data = request.get_json(silent=True) or {}
    restricted = data.get("is_restricted")
    if not isinstance(restricted, bool):
        return jsonify(error="is_restricted must be true or false"), 400
    if restricted and not trip.is_restricted:
        already_in = set(
            db.session.execute(
                select(TripAccess.user_id).where(TripAccess.trip_id == trip.id)
            ).scalars()
        )
        attendees = db.session.execute(
            select(TripParticipant.user_id).where(TripParticipant.trip_id == trip.id)
        ).scalars()
        for user_id in attendees:
            if user_id not in already_in:
                db.session.add(TripAccess(trip_id=trip.id, user_id=user_id))
    trip.is_restricted = restricted
    db.session.commit()
    return jsonify(_trip_access_dict(trip, org_id)), 200


@organizations_bp.post("/<int:org_id>/trips/<int:trip_id>/access/<int:user_id>")
@login_required
@organizer_required
def grant_trip_access(org_id: int, trip_id: int, user_id: int):
    """Let a member open a restricted trip."""
    trip = _get_organization_trip(org_id, trip_id)
    if trip is None:
        return jsonify(error="Organization trip not found"), 404
    if trip.is_archived:
        return jsonify(error="Archived trips cannot be changed"), 403
    roles = _org_roles(org_id)
    if user_id not in roles:
        return jsonify(error="User is not a member of this organization"), 400
    if roles[user_id] in ("owner", "organizer"):
        return jsonify(error="Owners and organizers always have access"), 400
    exists = db.session.execute(
        select(TripAccess.id).where(
            TripAccess.trip_id == trip_id, TripAccess.user_id == user_id
        )
    ).first()
    if exists is None:
        db.session.add(TripAccess(trip_id=trip_id, user_id=user_id))
        db.session.commit()
    return jsonify(_trip_access_dict(trip, org_id)), 200


@organizations_bp.delete("/<int:org_id>/trips/<int:trip_id>/access/<int:user_id>")
@login_required
@organizer_required
def revoke_trip_access(org_id: int, trip_id: int, user_id: int):
    """Take a member's access away and remove them from the trip."""
    trip = _get_organization_trip(org_id, trip_id)
    if trip is None:
        return jsonify(error="Organization trip not found"), 404
    if trip.is_archived:
        return jsonify(error="Archived trips cannot be changed"), 403
    roles = _org_roles(org_id)
    if user_id not in roles:
        return jsonify(error="User is not a member of this organization"), 400
    if roles[user_id] in ("owner", "organizer"):
        return jsonify(error="Owners and organizers always have access"), 400
    db.session.execute(
        delete(TripAccess).where(
            TripAccess.trip_id == trip_id, TripAccess.user_id == user_id
        )
    )
    _remove_trip_attendance(trip_id, user_id)
    db.session.commit()
    return jsonify(_trip_access_dict(trip, org_id)), 200


@organizations_bp.post("/<int:org_id>/trips")
@login_required
@organizer_required
def create_organization_trip(org_id: int):
    """Create an official trip and associate it with an organization."""
    organization = db.session.get(Organization, org_id)
    values, error = _parse_official_trip_dates(request.get_json(silent=True) or {})
    if error:
        return error
    trip = Trip(
        **values,
        owner_id=g.current_user.id,
        created_at=datetime.now(timezone.utc),
        participants_can_edit=False,
    )
    organization.trips_shared.append(trip)
    db.session.commit()
    return jsonify(_organization_trip_dict(trip, True)), 201


@organizations_bp.patch("/<int:org_id>/trips/<int:trip_id>")
@login_required
@organizer_required
def update_organization_trip(org_id: int, trip_id: int):
    """Update an official trip."""
    trip = _get_organization_trip(org_id, trip_id)
    if trip is None:
        return jsonify(error="Organization trip not found"), 404
    if not can_manage_trip(g.current_user.id, trip):
        return jsonify(error="Archived trips are view-only"), 403
    values, error = _parse_official_trip_dates(request.get_json(silent=True) or {})
    if error:
        return error
    trip.title = values["title"]
    trip.start_date = values["start_date"]
    trip.end_date = values["end_date"]
    db.session.commit()
    return jsonify(_organization_trip_dict(trip, True)), 200


@organizations_bp.post("/<int:org_id>/trips/<int:trip_id>/archive")
@login_required
@organizer_required
def archive_organization_trip(org_id: int, trip_id: int):
    """Archive an official trip."""
    trip = _get_organization_trip(org_id, trip_id)
    if trip is None:
        return jsonify(error="Organization trip not found"), 404
    # if trip.is_archived:
    #     return jsonify(error="Archived trips are view-only"), 403
    trip.is_archived = not trip.is_archived
    db.session.commit()
    return jsonify(
        _organization_trip_dict(trip, can_manage_trip(g.current_user.id, trip))
    ), 200


@organizations_bp.delete("/<int:org_id>/trips/<int:trip_id>")
@login_required
@organizer_required
def delete_organization_trip(org_id: int, trip_id: int):
    """Delete an official trip and its associated records."""
    trip = _get_organization_trip(org_id, trip_id)
    if trip is None:
        return jsonify(error="Organization trip not found"), 404
    if trip.is_archived:
        return jsonify(error="Archived trips are view-only"), 403
    db.session.delete(trip)
    db.session.commit()
    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>")
@login_required
@owner_required
def update_organization(org_id):
    """Update an existing organization."""
    organization = db.session.get(Organization, org_id)

    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    about = data.get("about", "").strip()
    member_limit = data.get("member_limit")
    is_public = data.get("is_public", False)
    request_to_join = data.get("request_to_join", False)

    if not title:
        return jsonify(error="Title cannot be empty"), 400
    if not about:
        return jsonify(error="About section cannot be empty"), 400
    if not member_limit:
        return jsonify(error="Member limit must be provided"), 400
    if member_limit is not None and (member_limit <= 1 or member_limit > 100):
        return jsonify(error="Member limit must be between 2 and 100"), 400
    if member_limit is not None and member_limit < organization.member_count:
        return jsonify(
            error="Member limit cannot be less than current member count"
        ), 400

    if "org_type" in data:
        org_type_raw = data["org_type"]
        org_type = org_type_raw.strip() if isinstance(org_type_raw, str) else None
        if org_type is not None and org_type not in VALID_ORG_TYPES:
            return jsonify(error=_INVALID_TYPE_MSG), 400
        organization.org_type = org_type

    organization.title = title
    organization.about = about
    organization.member_limit = member_limit
    organization.is_public = is_public
    organization.request_to_join = request_to_join

    if not organization.request_to_join or not organization.is_public:
        # Remove all pending join requests if request_to_join is set to False
        db.session.execute(
            organization_join_requests_table.delete().where(
                organization_join_requests_table.c.organization_id == organization.id
            )
        )

    db.session.commit()

    return jsonify(
        id=organization.id,
        title=organization.title,
        about=organization.about,
        owner_id=organization.owner_id,
        is_archived=organization.is_archived,
        member_limit=organization.member_limit,
        is_public=organization.is_public,
        request_to_join=organization.request_to_join,
        member_count=organization.member_count,
        org_type=organization.org_type,
    ), 200


@organizations_bp.delete("/<int:org_id>")
@login_required
@owner_required
def delete_organization(org_id):
    """Delete an organization."""
    organization = db.session.get(Organization, org_id)

    db.session.delete(organization)
    db.session.commit()

    delete_existing_org_chat(org_id)

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/archive")
@login_required
@owner_required
def toggle_archive_organization(org_id):
    """Toggle the archived status of an organization."""
    organization = db.session.get(Organization, org_id)

    organization.is_archived = not organization.is_archived
    db.session.commit()

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/request_to_join")
@login_required
def request_to_join_organization(org_id):
    """Request to join an organization."""
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    if not organization.is_public or not organization.request_to_join:
        return jsonify(error="This organization does not accept join requests"), 403

    if organization.owner_id == g.current_user.id:
        return jsonify(error="Owner cannot request to join their own organization"), 400

    association = db.session.execute(
        member_association_table.select().where(
            (member_association_table.c.user_id == g.current_user.id)
            & (member_association_table.c.organization_id == organization.id)
        )
    ).first()

    if association:
        return jsonify(error="User is already a member of this organization"), 400

    if g.current_user in organization.join_requests:
        return jsonify(
            error="User has already requested to join this organization"
        ), 400

    db.session.execute(
        insert(organization_join_requests_table).values(
            user_id=g.current_user.id, organization_id=organization.id
        )
    )
    db.session.commit()

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/cancel_request")
@login_required
def cancel_request_to_join_organization(org_id):
    """Cancel a request to join an organization."""
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    if g.current_user not in organization.join_requests:
        return jsonify(error="User has not requested to join this organization"), 400

    db.session.execute(
        organization_join_requests_table.delete().where(
            (organization_join_requests_table.c.user_id == g.current_user.id)
            & (organization_join_requests_table.c.organization_id == organization.id)
        )
    )
    db.session.commit()

    return jsonify(success=True), 200


@organizations_bp.get("/<int:org_id>/join_requests")
@login_required
@organizer_required
def list_org_join_requests(org_id):
    """List all join requests for a specific organization."""
    organization = db.session.get(Organization, org_id)

    return jsonify(
        join_requests=[
            {"id": user.id, "username": user.username}
            for user in organization.join_requests
        ]
    ), 200


@organizations_bp.get("/my_join_requests")
@login_required
def list_my_join_requests():
    """List all organizations the logged-in user has requested to join."""
    return jsonify(
        join_requests=[
            {"id": org.id, "title": org.title}
            for org in g.current_user.org_join_requests
        ]
    ), 200


@organizations_bp.post("/<int:org_id>/accept_request/<int:user_id>")
@login_required
@organizer_required
def accept_join_request(org_id, user_id):
    """Accept a user's request to join an organization."""
    organization = db.session.get(Organization, org_id)

    user = db.session.get(User, user_id)
    if not user:
        return jsonify(error="User not found"), 404

    association = db.session.execute(
        member_association_table.select().where(
            (member_association_table.c.user_id == user.id)
            & (member_association_table.c.organization_id == organization.id)
        )
    ).first()

    if association:
        return jsonify(error="User is already a member of this organization"), 400

    if user not in organization.join_requests:
        return jsonify(error="User has not requested to join this organization"), 400

    if organization.member_count >= organization.member_limit:
        return jsonify(error="Cannot accept request. Member limit reached."), 400

    db.session.execute(
        insert(member_association_table).values(
            user_id=user.id, organization_id=organization.id, role="member"
        )
    )
    db.session.execute(
        organization_join_requests_table.delete().where(
            (organization_join_requests_table.c.user_id == user.id)
            & (organization_join_requests_table.c.organization_id == organization.id)
        )
    )
    # The user is a member now, so any invitation to join is no longer needed.
    _delete_invitation(organization.id, user.id)
    db.session.commit()
    organization.member_count += 1
    db.session.commit()
    add_member_to_org_chat(organization.id, user)

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/reject_request/<int:user_id>")
@login_required
@organizer_required
def reject_join_request(org_id, user_id):
    """Reject a user's request to join an organization."""
    organization = db.session.get(Organization, org_id)

    user = db.session.get(User, user_id)
    if not user:
        return jsonify(error="User not found"), 404

    if user not in organization.join_requests:
        return jsonify(error="User has not requested to join this organization"), 400

    db.session.execute(
        organization_join_requests_table.delete().where(
            (organization_join_requests_table.c.user_id == user.id)
            & (organization_join_requests_table.c.organization_id == organization.id)
        )
    )
    db.session.commit()

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/join")
@login_required
def join_organization(org_id):
    """Join an organization directly if it's public and doesn't require approval."""
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    if not organization.is_public or organization.request_to_join:
        return jsonify(error="This organization cannot be joined directly"), 403

    user_id = g.current_user.id
    if user_id == organization.owner_id:
        return jsonify(error="Owner cannot join their own organization"), 400

    if g.current_user in organization.all_members:
        return jsonify(error="User is already a member of this organization"), 400

    if organization.member_count >= organization.member_limit:
        return jsonify(error="Cannot join organization. Member limit reached."), 400

    db.session.execute(
        insert(member_association_table).values(
            user_id=user_id, organization_id=organization.id, role="member"
        )
    )
    # The user is a member now, so any invitation to join is no longer needed.
    _delete_invitation(organization.id, user_id)
    db.session.commit()
    organization.member_count += 1
    db.session.commit()
    add_member_to_org_chat(organization.id, g.current_user)

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/leave")
@login_required
@membership_required
def leave_organization(org_id):
    """Leave an organization."""
    organization = db.session.get(Organization, org_id)

    user_id = g.current_user.id
    if user_id == organization.owner_id:
        return jsonify(error="Owner cannot leave their own organization"), 400

    db.session.execute(
        member_association_table.delete().where(
            (member_association_table.c.user_id == user_id)
            & (member_association_table.c.organization_id == organization.id)
        )
    )
    _remove_org_attendance(organization.id, user_id)
    db.session.commit()
    organization.member_count -= 1
    db.session.commit()
    remove_member_from_org_chat(organization.id, user_id)

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/promote/<int:user_id>")
@login_required
@owner_required
def promote_to_organizer(org_id, user_id):
    """Promote a member to an organizer."""
    organization = db.session.get(Organization, org_id)

    if user_id == organization.owner_id:
        return jsonify(error="Owner cannot promote themselves"), 400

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

    sync_org_chat_role(org_id, db.session.get(User, user_id), is_staff=True)

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/demote/<int:user_id>")
@login_required
@owner_required
def demote_to_member(org_id, user_id):
    """Demote an organizer to a member."""
    organization = db.session.get(Organization, org_id)

    if user_id == organization.owner_id:
        return jsonify(error="Owner cannot demote themselves"), 400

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

    sync_org_chat_role(org_id, db.session.get(User, user_id), is_staff=False)

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/transfer/<int:user_id>")
@login_required
@owner_required
def transfer_ownership(org_id, user_id):
    """Transfer ownership of an organization to another member."""
    organization = db.session.get(Organization, org_id)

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

    sync_org_chat_role(org_id, db.session.get(User, user_id), is_staff=True)

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/remove/<int:user_id>")
@login_required
@organizer_required
def remove_member(org_id, user_id):
    """Remove a member from an organization. Only the owner can remove organizers."""
    organization = db.session.get(Organization, org_id)

    if user_id == organization.owner_id:
        return jsonify(error="The owner cannot be removed"), 400

    if user_id == g.current_user.id:
        return jsonify(error="Use leave to leave the organization"), 400

    association = db.session.execute(
        member_association_table.select().where(
            (member_association_table.c.user_id == user_id)
            & (member_association_table.c.organization_id == organization.id)
        )
    ).first()

    if not association:
        return jsonify(error="User is not a member of this organization"), 400

    if association.role == "organizer" and g.current_user.id != organization.owner_id:
        return jsonify(error="Only the owner can remove an organizer"), 403

    db.session.execute(
        member_association_table.delete().where(
            (member_association_table.c.user_id == user_id)
            & (member_association_table.c.organization_id == organization.id)
        )
    )
    _remove_org_attendance(organization.id, user_id)
    db.session.commit()
    organization.member_count -= 1
    db.session.commit()
    remove_member_from_org_chat(organization.id, user_id)

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/invite")
@login_required
@organizer_required
def invite_user(org_id):
    """Invite a user (by username) to join an organization."""
    organization = db.session.get(Organization, org_id)

    data = request.get_json(silent=True) or {}
    username = data.get("username")
    if not isinstance(username, str) or not username.strip():
        return jsonify(error="username is required"), 400

    invitee = db.session.execute(
        db.select(User).where(User.username == username.strip().lower())
    ).scalar()
    if invitee is None:
        return jsonify(error="User not found."), 404

    if invitee.id == g.current_user.id:
        return jsonify(error="You can't invite yourself."), 400

    if invitee in organization.all_members:
        return jsonify(error="User is already a member of this organization"), 400

    block_message = get_block_message(g.current_user.id, invitee.id)
    if block_message:
        return jsonify(error=block_message), 403

    existing = db.session.execute(
        db.select(OrganizationInvitation).where(
            OrganizationInvitation.organization_id == organization.id,
            OrganizationInvitation.invitee_id == invitee.id,
        )
    ).scalar()
    if existing:
        return jsonify(error="User has already been invited"), 400

    if organization.member_count >= organization.member_limit:
        return jsonify(error="Cannot invite. Member limit reached."), 400

    db.session.add(
        OrganizationInvitation(
            organization_id=organization.id,
            invitee_id=invitee.id,
            inviter_id=g.current_user.id,
        )
    )
    notify_org_invitation(organization.id, invitee.id)
    db.session.commit()

    return jsonify(
        id=invitee.id,
        username=invitee.username,
        display_name=invitee.display_name,
        profile_picture_url=invitee.profile_picture_url,
    ), 201


@organizations_bp.get("/<int:org_id>/invitations")
@login_required
@organizer_required
def list_org_invitations(org_id):
    """List the pending invitations sent by an organization."""
    invitations = (
        db.session.execute(
            db.select(OrganizationInvitation)
            .where(OrganizationInvitation.organization_id == org_id)
            .join(User, User.id == OrganizationInvitation.invitee_id)
            .order_by(User.username)
        )
        .scalars()
        .all()
    )
    return jsonify(
        invitations=[
            {"id": i.invitee.id, "username": i.invitee.username} for i in invitations
        ]
    ), 200


@organizations_bp.post("/<int:org_id>/cancel_invite/<int:user_id>")
@login_required
@organizer_required
def cancel_invite(org_id, user_id):
    """Cancel a pending invitation."""
    invitation = db.session.execute(
        db.select(OrganizationInvitation).where(
            OrganizationInvitation.organization_id == org_id,
            OrganizationInvitation.invitee_id == user_id,
        )
    ).scalar()
    if not invitation:
        return jsonify(error="User has not been invited to this organization"), 400

    db.session.delete(invitation)
    db.session.commit()
    return jsonify(success=True), 200


@organizations_bp.get("/my_invitations")
@login_required
def list_my_invitations():
    """List the organization invitations the logged-in user has received."""
    invitations = (
        db.session.execute(
            db.select(OrganizationInvitation)
            .where(OrganizationInvitation.invitee_id == g.current_user.id)
            .join(Organization)
            .order_by(Organization.title)
        )
        .scalars()
        .all()
    )
    return jsonify(
        invitations=[
            {
                "organization_id": i.organization.id,
                "title": i.organization.title,
                "inviter": i.inviter.username,
            }
            for i in invitations
        ]
    ), 200


def _get_my_invitation(org_id):
    """Return the logged-in user's invitation to this organization, or None."""
    return db.session.execute(
        db.select(OrganizationInvitation).where(
            OrganizationInvitation.organization_id == org_id,
            OrganizationInvitation.invitee_id == g.current_user.id,
        )
    ).scalar()


@organizations_bp.post("/<int:org_id>/accept_invite")
@login_required
def accept_invite(org_id):
    """Accept an invitation to join an organization."""
    organization = db.session.get(Organization, org_id)
    if not organization:
        return jsonify(error="Organization not found"), 404

    invitation = _get_my_invitation(org_id)
    if not invitation:
        return jsonify(error="You have not been invited to this organization"), 400

    if g.current_user in organization.all_members:
        db.session.delete(invitation)
        db.session.commit()
        return jsonify(error="User is already a member of this organization"), 400

    if organization.member_count >= organization.member_limit:
        return jsonify(error="Cannot join organization. Member limit reached."), 400

    db.session.execute(
        insert(member_association_table).values(
            user_id=g.current_user.id, organization_id=organization.id, role="member"
        )
    )
    db.session.delete(invitation)
    # The user is a member now, so any request to join is no longer needed.
    db.session.execute(
        organization_join_requests_table.delete().where(
            (organization_join_requests_table.c.user_id == g.current_user.id)
            & (organization_join_requests_table.c.organization_id == organization.id)
        )
    )
    db.session.commit()
    organization.member_count += 1
    db.session.commit()
    add_member_to_org_chat(organization.id, g.current_user)

    return jsonify(success=True), 200


@organizations_bp.post("/<int:org_id>/decline_invite")
@login_required
def decline_invite(org_id):
    """Decline an invitation to join an organization."""
    invitation = _get_my_invitation(org_id)
    if not invitation:
        return jsonify(error="You have not been invited to this organization"), 400

    db.session.delete(invitation)
    db.session.commit()
    return jsonify(success=True), 200


MAX_ANNOUNCEMENT_TITLE = 200
MAX_ANNOUNCEMENT_MESSAGE = 2000


def _announcement_dict(announcement: OrganizationAnnouncement) -> dict:
    """Serialize an announcement with its author and dates."""
    author = announcement.author
    return {
        "id": announcement.id,
        "title": announcement.title,
        "message": announcement.message,
        "created_at": announcement.created_at.isoformat(),
        "updated_at": (
            announcement.updated_at.isoformat() if announcement.updated_at else None
        ),
        "author": (
            None
            if author is None
            else {
                "id": author.id,
                "username": author.username,
                "display_name": author.display_name,
                "profile_picture_url": author.profile_picture_url,
            }
        ),
    }


def _parse_announcement(data: dict):
    """Validate the title and message, returning (values, error_response)."""
    title = data.get("title")
    message = data.get("message")
    if not (
        isinstance(title, str)
        and title.strip()
        and isinstance(message, str)
        and message.strip()
    ):
        return None, (jsonify(error="title and message are required"), 400)
    title = title.strip()
    message = message.strip()
    if len(title) > MAX_ANNOUNCEMENT_TITLE:
        return None, (
            jsonify(error=f"title must be {MAX_ANNOUNCEMENT_TITLE} characters or less"),
            400,
        )
    if len(message) > MAX_ANNOUNCEMENT_MESSAGE:
        return None, (
            jsonify(
                error=f"message must be {MAX_ANNOUNCEMENT_MESSAGE} characters or less"
            ),
            400,
        )
    return {"title": title, "message": message}, None


def _get_announcement(org_id: int, announcement_id: int):
    """Load an announcement only when it belongs to the requested organization."""
    return db.session.execute(
        select(OrganizationAnnouncement).where(
            OrganizationAnnouncement.organization_id == org_id,
            OrganizationAnnouncement.id == announcement_id,
        )
    ).scalar_one_or_none()


@organizations_bp.get("/<int:org_id>/announcements")
@login_required
@membership_required
def list_announcements(org_id: int):
    """List an organization's announcements, newest first. Members only.

    can_manage tells the page whether to show the post/edit/delete controls,
    so it is false for everyone once the organization is archived.
    """
    organization = db.session.get(Organization, org_id)
    announcements = (
        db.session.execute(
            select(OrganizationAnnouncement)
            .where(OrganizationAnnouncement.organization_id == org_id)
            .order_by(
                OrganizationAnnouncement.created_at.desc(),
                OrganizationAnnouncement.id.desc(),
            )
        )
        .scalars()
        .all()
    )
    return jsonify(
        announcements=[_announcement_dict(a) for a in announcements],
        can_manage=is_org_organizer_owner(org_id, g.current_user.id)
        and not organization.is_archived,
    ), 200


@organizations_bp.post("/<int:org_id>/announcements")
@login_required
@organizer_required
def create_announcement(org_id: int):
    """Post an announcement. Only the owner and organizers can do this."""
    organization = db.session.get(Organization, org_id)
    if organization.is_archived:
        return jsonify(error="Archived organizations are view-only"), 403
    values, error = _parse_announcement(request.get_json(silent=True) or {})
    if error:
        return error
    announcement = OrganizationAnnouncement(
        organization_id=org_id, author_id=g.current_user.id, **values
    )
    db.session.add(announcement)
    db.session.commit()
    return jsonify(_announcement_dict(announcement)), 201


@organizations_bp.patch("/<int:org_id>/announcements/<int:announcement_id>")
@login_required
@organizer_required
def update_announcement(org_id: int, announcement_id: int):
    """Edit an announcement. Only the owner and organizers can do this."""
    organization = db.session.get(Organization, org_id)
    if organization.is_archived:
        return jsonify(error="Archived organizations are view-only"), 403
    announcement = _get_announcement(org_id, announcement_id)
    if announcement is None:
        return jsonify(error="Announcement not found"), 404
    values, error = _parse_announcement(request.get_json(silent=True) or {})
    if error:
        return error
    announcement.title = values["title"]
    announcement.message = values["message"]
    announcement.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify(_announcement_dict(announcement)), 200


@organizations_bp.delete("/<int:org_id>/announcements/<int:announcement_id>")
@login_required
@organizer_required
def delete_announcement(org_id: int, announcement_id: int):
    """Delete an announcement. Only the owner and organizers can do this."""
    organization = db.session.get(Organization, org_id)
    if organization.is_archived:
        return jsonify(error="Archived organizations are view-only"), 403
    announcement = _get_announcement(org_id, announcement_id)
    if announcement is None:
        return jsonify(error="Announcement not found"), 404
    db.session.delete(announcement)
    db.session.commit()
    return jsonify(success=True), 200
