"""Bug report routes."""

import os

from flask import Blueprint, g, jsonify, request
from sqlalchemy import select

from auth_utils import login_required
from extensions import db
from models import BugReport, User

bug_reports_bp = Blueprint("bug_reports", __name__, url_prefix="/api/bug-reports")

MAX_DESCRIPTION_LENGTH = 5000


def _admin_usernames() -> set[str]:
    """Return authorized usernames from BUG_REPORT_ADMINS env var."""
    raw = os.environ.get("BUG_REPORT_ADMINS", "")
    return {u.strip() for u in raw.split(",") if u.strip()}


@bug_reports_bp.post("")
@login_required
def submit_bug_report():
    """Submit a bug report from the logged-in user."""
    data = request.get_json(silent=True) or {}
    raw = data.get("description") if isinstance(data, dict) else None

    if not isinstance(raw, str):
        return jsonify(error="description is required"), 400

    description = raw.strip()
    if not description:
        return jsonify(error="description is required"), 400

    if len(description) > MAX_DESCRIPTION_LENGTH:
        return jsonify(error="description must be 5000 characters or fewer"), 400

    report = BugReport(user_id=g.current_user.id, description=description)
    db.session.add(report)
    db.session.commit()

    return (
        jsonify(
            id=report.id,
            description=report.description,
            created_at=report.created_at.isoformat(),
        ),
        201,
    )


@bug_reports_bp.get("")
@login_required
def list_bug_reports():
    """Return all bug reports; restricted to authorized developers."""
    admins = _admin_usernames()
    if not admins or g.current_user.username not in admins:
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
