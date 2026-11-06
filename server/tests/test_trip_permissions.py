"""Tests for participant editing permissions (Story #10)."""

import pytest

DAY = "2027-01-03"
OTHER_DAY = "2027-01-04"
PARTICIPANT = "s7_participant"
OUTSIDER = "s7_diff"


# ---------- helpers ----------


def set_can_edit(c, trip_id, username, value):
    return c.patch(
        f"/api/trips/{trip_id}/participants/{username}", json={"can_edit": value}
    )


def create_activity(c, trip_id, title="Tour", day=DAY):
    return c.post(
        f"/api/trips/{trip_id}/activities",
        json={"title": title, "date": day, "location": "Somewhere"},
    )


def participants(c, trip_id):
    return c.get(f"/api/trips/{trip_id}/participants").get_json()["participants"]


def edit_requests(trip_id, activity_id):
    """(method, url, body) for every action that requires edit permission."""
    base = f"/api/trips/{trip_id}"
    return [
        # Created on another day so it doesn't affect the reorder below
        (
            "post",
            f"{base}/activities",
            {"title": "New", "date": OTHER_DAY, "location": "X"},
        ),
        ("patch", f"{base}/activities/{activity_id}", {"title": "Renamed"}),
        ("patch", f"{base}/activities/{activity_id}/note", {"note": "hello"}),
        (
            "put",
            f"{base}/activities/order",
            {"date": DAY, "activity_ids": [activity_id]},
        ),
        (
            "post",
            base,
            {
                "title": "Renamed trip",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
            },
        ),
        (
            "delete",
            f"{base}/activities/{activity_id}",
            None,
        ),  # keep last: removes the activity
    ]


def send(c, method, url, body):
    return (
        getattr(c, method)(url, json=body)
        if body is not None
        else getattr(c, method)(url)
    )


# ---------- fixtures (built on conftest's participant_client / diff_client) ----------


@pytest.fixture()
def viewer(participant_client):
    """A participant without editing permission."""
    return participant_client


@pytest.fixture()
def editor(client, test_trip, participant_client):
    """The same participant, after the owner grants editing permission."""
    assert set_can_edit(client, test_trip, PARTICIPANT, True).status_code == 200
    return participant_client


@pytest.fixture()
def outsider(diff_client):
    """Logged in, but not on the trip."""
    return diff_client


@pytest.fixture()
def activity_id(client, test_trip):
    res = create_activity(client, test_trip)
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


# ---------- criteria 1 & 5: owner grants/removes, and it persists ----------


class TestManagingPermissions:
    def test_participant_starts_without_edit_permission(
        self, client, test_trip, viewer
    ):
        assert {"username": PARTICIPANT, "can_edit": False} in participants(
            client, test_trip
        )

    def test_owner_grants_and_it_persists(self, client, test_trip, viewer):
        res = set_can_edit(client, test_trip, PARTICIPANT, True)
        assert res.status_code == 200
        assert res.get_json()["can_edit"] is True
        assert {"username": PARTICIPANT, "can_edit": True} in participants(
            client, test_trip
        )

    def test_owner_removes_and_it_persists(self, client, test_trip, editor):
        res = set_can_edit(client, test_trip, PARTICIPANT, False)
        assert res.status_code == 200
        assert {"username": PARTICIPANT, "can_edit": False} in participants(
            client, test_trip
        )

    def test_viewer_cannot_grant_themselves(self, test_trip, viewer):
        assert set_can_edit(viewer, test_trip, PARTICIPANT, True).status_code == 403

    def test_editor_cannot_change_permissions(self, test_trip, editor):
        assert set_can_edit(editor, test_trip, PARTICIPANT, False).status_code == 403

    @pytest.mark.parametrize("value", ["true", 1, None])
    def test_can_edit_must_be_boolean(self, client, test_trip, viewer, value):
        assert set_can_edit(client, test_trip, PARTICIPANT, value).status_code == 400

    def test_non_participant_not_found(self, client, test_trip, outsider):
        assert set_can_edit(client, test_trip, OUTSIDER, True).status_code == 404

    def test_nonexistent_trip(self, client):
        assert set_can_edit(client, 999999, PARTICIPANT, True).status_code == 404


# ---------- criterion 2: editors can edit trip details and itinerary ----------


class TestEditorAccess:
    def test_editor_can_make_every_edit(self, editor, test_trip, activity_id):
        for method, url, body in edit_requests(test_trip, activity_id):
            res = send(editor, method, url, body)
            assert res.status_code in (200, 201), (
                f"{method.upper()} {url} -> {res.status_code} {res.get_json()}"
            )

    def test_trip_flags_for_editor(self, editor, test_trip):
        body = editor.get(f"/api/trips/{test_trip}").get_json()
        assert body["can_edit"] is True
        assert body["is_owner"] is False

    def test_trip_flags_for_owner(self, client, test_trip):
        body = client.get(f"/api/trips/{test_trip}").get_json()
        assert body["can_edit"] is True
        assert body["is_owner"] is True

    @pytest.mark.parametrize(
        "method, path, body",
        [
            ("delete", "", None),  # delete trip
            # ("post", "/archive", None),
            ("post", "/invitations", {"username": "someone"}),
            ("post", "/participants", {"username": "someone"}),
            ("delete", f"/participants/{PARTICIPANT}", None),  # remove a participant
        ],
    )
    def test_editor_cannot_do_owner_only_actions(
        self, editor, test_trip, method, path, body
    ):
        res = send(editor, method, f"/api/trips/{test_trip}{path}", body)
        assert res.status_code == 403


# ---------- criteria 3 & 4: viewers and removed editors are view-only ----------


class TestViewOnlyAccess:
    def test_viewer_rejected_on_every_edit(self, viewer, test_trip, activity_id):
        for method, url, body in edit_requests(test_trip, activity_id):
            res = send(viewer, method, url, body)
            assert res.status_code == 403, (
                f"{method.upper()} {url} -> {res.status_code}"
            )

    def test_viewer_can_still_view(self, viewer, test_trip):
        assert viewer.get(f"/api/trips/{test_trip}").status_code == 200
        assert viewer.get(f"/api/trips/{test_trip}/activities").status_code == 200
        assert viewer.get(f"/api/trips/{test_trip}/participants").status_code == 200

    def test_trip_flags_for_viewer(self, viewer, test_trip):
        body = viewer.get(f"/api/trips/{test_trip}").get_json()
        assert body["can_edit"] is False
        assert body["is_owner"] is False

    def test_removed_editor_is_rejected_but_can_view(
        self, client, editor, test_trip, activity_id
    ):
        assert (
            create_activity(editor, test_trip).status_code == 201
        )  # works while granted
        set_can_edit(client, test_trip, PARTICIPANT, False)
        assert (
            create_activity(editor, test_trip).status_code == 403
        )  # rejected after removal
        assert editor.get(f"/api/trips/{test_trip}/activities").status_code == 200
        assert editor.get(f"/api/trips/{test_trip}").get_json()["can_edit"] is False

    def test_edits_rejected_leave_data_unchanged(
        self, client, viewer, test_trip, activity_id
    ):
        viewer.patch(
            f"/api/trips/{test_trip}/activities/{activity_id}", json={"title": "Hacked"}
        )
        acts = client.get(f"/api/trips/{test_trip}/activities").get_json()["activities"]
        assert next(a for a in acts if a["id"] == activity_id)["title"] == "Tour"

    def test_outsider_cannot_view_or_edit(self, outsider, test_trip):
        assert outsider.get(f"/api/trips/{test_trip}").status_code == 403
        assert outsider.get(f"/api/trips/{test_trip}/activities").status_code == 403
        assert create_activity(outsider, test_trip).status_code == 403


# ---------- trip-level participants_can_edit (requires the update_trip fix) ----------


class TestParticipantsCanEditFlag:
    TRIP_BODY = {"title": "T", "start_date": "2027-01-01", "end_date": "2027-01-10"}

    def test_editor_update_does_not_reset_flag(self, client, editor, test_trip):
        # test_trip is created with participants_can_edit=True
        res = editor.post(f"/api/trips/{test_trip}", json=self.TRIP_BODY)
        assert res.status_code == 200
        assert (
            client.get(f"/api/trips/{test_trip}").get_json()["participants_can_edit"]
            is True
        )

    def test_editor_cannot_change_flag(self, editor, test_trip):
        res = editor.post(
            f"/api/trips/{test_trip}",
            json={**self.TRIP_BODY, "participants_can_edit": False},
        )
        assert res.status_code == 403

    def test_owner_can_change_flag(self, client, test_trip):
        res = client.post(
            f"/api/trips/{test_trip}",
            json={**self.TRIP_BODY, "participants_can_edit": False},
        )
        assert res.status_code == 200
        assert (
            client.get(f"/api/trips/{test_trip}").get_json()["participants_can_edit"]
            is False
        )
