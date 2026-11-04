"""Bug report routes."""

import os

from flask import Blueprint, g, jsonify, request
from sqlalchemy import select

from auth_utils import login_required
from extensions import db
from models import BugReport, User

bug_reports_bp = Blueprint("bug_reports", __name__, url_prefix="/api/bug-reports")

MAX_TITLE_LENGTH = 150
MAX_DESCRIPTION_LENGTH = 5000


def _admin_ids() -> set[int]:
    """Return authorized user IDs from BUG_REPORT_ADMIN_IDS env var.

    The env var is a comma-separated list of integer user IDs, e.g.
    ``BUG_REPORT_ADMIN_IDS=16``.  Using IDs rather than usernames means admin
    access is tied to the specific account and cannot be accidentally granted
    or revoked by a username change.
    """
    raw = os.environ.get("BUG_REPORT_ADMIN_IDS", "")
    ids: set[int] = set()
    for token in raw.split(","):
        token = token.strip()
        if token.isdigit():
            ids.add(int(token))
    return ids


@bug_reports_bp.get("/is_admin")
@login_required
def check_is_admin():
    """Return whether the current user is a bug-report admin.

    Always 200 for authenticated users — never 403.  The frontend uses this
    to decide whether to show the Admin Dashboard link.  The actual data
    endpoint (GET /) still enforces the admin check independently.
    Does not expose the admin ID list.
    """
    return jsonify(is_admin=g.current_user.id in _admin_ids()), 200


@bug_reports_bp.post("")
@login_required
def submit_bug_report():
    """Submit a bug report from the logged-in user."""
    data = request.get_json(silent=True) or {}

    raw_title = data.get("title") if isinstance(data, dict) else None
    raw_description = data.get("description") if isinstance(data, dict) else None

    if not isinstance(raw_title, str):
        return jsonify(error="title is required"), 400
    title = raw_title.strip()
    if not title:
        return jsonify(error="title is required"), 400
    if len(title) > MAX_TITLE_LENGTH:
        return jsonify(error="title must be 150 characters or fewer"), 400

    if not isinstance(raw_description, str):
        return jsonify(error="description is required"), 400
    description = raw_description.strip()
    if not description:
        return jsonify(error="description is required"), 400
    if len(description) > MAX_DESCRIPTION_LENGTH:
        return jsonify(error="description must be 5000 characters or fewer"), 400

    report = BugReport(
        user_id=g.current_user.id,
        title=title,
        description=description,
    )
    db.session.add(report)
    db.session.commit()

    return (
        jsonify(
            id=report.id,
            title=report.title,
            description=report.description,
            created_at=report.created_at.isoformat(),
        ),
        201,
    )


@bug_reports_bp.delete("/<int:report_id>")
@login_required
def delete_bug_report(report_id):
    """Permanently delete a bug report. Restricted to authorized administrators."""
    if g.current_user.id not in _admin_ids():
        return jsonify(error="Access denied."), 403

    report = db.session.get(BugReport, report_id)
    if report is None:
        return jsonify(error="Report not found."), 404

    db.session.delete(report)
    db.session.commit()
    return "", 204


@bug_reports_bp.get("")
@login_required
def list_bug_reports():
    """Return all bug reports; restricted to authorized administrators."""
    if g.current_user.id not in _admin_ids():
        return jsonify(error="Access denied."), 403

    rows = db.session.execute(
        select(BugReport, User.username)
        .join(User, User.id == BugReport.user_id)
        .order_by(BugReport.created_at.desc())
    ).all()

    return (
        jsonify(
            reports=[
                {
                    "id": report.id,
                    "title": report.title,
                    "description": report.description,
                    "user_id": report.user_id,
                    "submitted_by": username,
                    "created_at": report.created_at.isoformat(),
                }
                for report, username in rows
            ]
        ),
        200,
    )
