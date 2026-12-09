"""Tests for application status lifecycle, officer endpoints, and event notifications."""
import pytest
from sqlalchemy import select

from app.models import ApplicationStatus, LoanApplication
from app.models.notification import Notification, NotificationChannel
from app.models.status_history import StatusHistory
from app.models.user import User, UserType
from app.seed_data import seed_loan_products
from app.utils.auth import hash_password
from app.utils.status_transitions import ALLOWED_TRANSITIONS, can_transition
from tests.test_loans_api import make_profile

OFFICER_URL = "/api/officer/applications"
APPLY_URL = "/api/loans/apply"
APPLY_BODY = {"product_id": 1, "loan_amount": 200000, "tenure_months": 24}


@pytest.fixture(autouse=True)
def products(db):
    seed_loan_products(db)


@pytest.fixture
def alice(make_user, client, db):
    headers, user_id = make_user()
    make_profile(client, headers, db)
    return headers, user_id


def _make_officer(db) -> tuple[dict, int]:
    """Create an officer user and return (auth_headers, user_id)."""
    officer = User(
        email="officer_test@bankpilot.com",
        phone="+919000099999",
        password_hash=hash_password("Officer123"),
        user_type=UserType.OFFICER,
        is_active=True,
        is_verified=True,
    )
    db.add(officer)
    db.commit()
    db.refresh(officer)
    return officer


@pytest.fixture
def officer(db, client):
    user = _make_officer(db)
    token = client.post(
        "/api/auth/login",
        json={"email": user.email, "password": "Officer123"},
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, user.user_id


def _submit_application(client, headers):
    r = client.post(APPLY_URL, json=APPLY_BODY, headers=headers)
    assert r.status_code == 201, r.json()
    return r.json()["application_id"]


# --- Pure transition logic ---------------------------------------------------


class TestCanTransition:
    def test_submitted_to_under_review(self):
        assert can_transition(ApplicationStatus.SUBMITTED, ApplicationStatus.UNDER_REVIEW)

    def test_under_review_to_approved(self):
        assert can_transition(ApplicationStatus.UNDER_REVIEW, ApplicationStatus.APPROVED)

    def test_under_review_to_rejected(self):
        assert can_transition(ApplicationStatus.UNDER_REVIEW, ApplicationStatus.REJECTED)

    def test_approved_to_disbursed(self):
        assert can_transition(ApplicationStatus.APPROVED, ApplicationStatus.DISBURSED)

    def test_submitted_to_approved_blocked(self):
        assert not can_transition(ApplicationStatus.SUBMITTED, ApplicationStatus.APPROVED)

    def test_rejected_to_anything_blocked(self):
        for s in ApplicationStatus:
            assert not can_transition(ApplicationStatus.REJECTED, s)

    def test_disbursed_to_anything_blocked(self):
        for s in ApplicationStatus:
            assert not can_transition(ApplicationStatus.DISBURSED, s)

    def test_submitted_to_rejected_blocked(self):
        assert not can_transition(ApplicationStatus.SUBMITTED, ApplicationStatus.REJECTED)

    def test_approved_to_under_review_blocked(self):
        assert not can_transition(ApplicationStatus.APPROVED, ApplicationStatus.UNDER_REVIEW)


# --- Officer endpoint access --------------------------------------------------


class TestOfficerAccess:
    def test_customer_gets_403(self, client, alice):
        r = client.get(OFFICER_URL, headers=alice[0])
        assert r.status_code == 403

    def test_anonymous_gets_401(self, client):
        assert client.get(OFFICER_URL).status_code == 401

    def test_officer_gets_200(self, client, officer):
        r = client.get(OFFICER_URL, headers=officer[0])
        assert r.status_code == 200


# --- Status change via officer -------------------------------------------------


class TestStatusChange:
    def test_valid_transition(self, client, alice, officer, db):
        app_id = _submit_application(client, alice[0])

        r = client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "under_review", "note": "Reviewing documents"},
            headers=officer[0],
        )
        assert r.status_code == 200
        assert r.json()["status"] == "under_review"

    def test_invalid_transition_409(self, client, alice, officer):
        app_id = _submit_application(client, alice[0])

        r = client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "approved"},
            headers=officer[0],
        )
        assert r.status_code == 409

    def test_nonexistent_application_404(self, client, officer):
        r = client.patch(
            f"{OFFICER_URL}/99999/status",
            json={"status": "under_review"},
            headers=officer[0],
        )
        assert r.status_code == 404

    def test_customer_cannot_change_status(self, client, alice):
        app_id = _submit_application(client, alice[0])
        r = client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "under_review"},
            headers=alice[0],
        )
        assert r.status_code == 403

    def test_full_lifecycle(self, client, alice, officer):
        app_id = _submit_application(client, alice[0])

        for new_status in ["under_review", "approved", "disbursed"]:
            r = client.patch(
                f"{OFFICER_URL}/{app_id}/status",
                json={"status": new_status},
                headers=officer[0],
            )
            assert r.status_code == 200, f"Failed at {new_status}: {r.json()}"
            assert r.json()["status"] == new_status

    def test_rejection_path(self, client, alice, officer):
        app_id = _submit_application(client, alice[0])

        client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "under_review"},
            headers=officer[0],
        )
        r = client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "rejected", "note": "Insufficient documents"},
            headers=officer[0],
        )
        assert r.status_code == 200
        assert r.json()["status"] == "rejected"


# --- History rows written -----------------------------------------------------


class TestStatusHistory:
    def test_history_rows_created(self, client, alice, officer, db):
        app_id = _submit_application(client, alice[0])

        client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "under_review"},
            headers=officer[0],
        )
        client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "approved", "note": "All good"},
            headers=officer[0],
        )

        rows = db.scalars(
            select(StatusHistory)
            .where(StatusHistory.application_id == app_id)
            .order_by(StatusHistory.created_at)
        ).all()
        assert len(rows) == 2
        assert rows[0].from_status == ApplicationStatus.SUBMITTED
        assert rows[0].to_status == ApplicationStatus.UNDER_REVIEW
        assert rows[1].from_status == ApplicationStatus.UNDER_REVIEW
        assert rows[1].to_status == ApplicationStatus.APPROVED
        assert rows[1].note == "All good"

    def test_history_includes_changed_by(self, client, alice, officer, db):
        app_id = _submit_application(client, alice[0])
        client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "under_review"},
            headers=officer[0],
        )
        row = db.scalars(
            select(StatusHistory).where(StatusHistory.application_id == app_id)
        ).first()
        assert row.changed_by == officer[1]

    def test_failed_transition_writes_no_history(self, client, alice, officer, db):
        app_id = _submit_application(client, alice[0])
        client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "approved"},
            headers=officer[0],
        )
        rows = db.scalars(
            select(StatusHistory).where(StatusHistory.application_id == app_id)
        ).all()
        assert len(rows) == 0


# --- Notifications on status change -------------------------------------------


class TestStatusChangeNotifications:
    def test_notification_created_on_transition(self, client, alice, officer, db):
        app_id = _submit_application(client, alice[0])

        client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "under_review"},
            headers=officer[0],
        )

        notifs = db.scalars(
            select(Notification).where(
                Notification.event_type == "application_status_changed",
                Notification.user_id == alice[1],
            )
        ).all()
        assert len(notifs) >= 1
        in_app = [n for n in notifs if n.channel == NotificationChannel.IN_APP]
        sms = [n for n in notifs if n.channel == NotificationChannel.SMS]
        assert len(in_app) == 1
        assert len(sms) == 1

    def test_each_transition_enqueues_one_notification(self, client, alice, officer, db):
        app_id = _submit_application(client, alice[0])

        for new_status in ["under_review", "approved", "disbursed"]:
            client.patch(
                f"{OFFICER_URL}/{app_id}/status",
                json={"status": new_status},
                headers=officer[0],
            )

        in_app_notifs = db.scalars(
            select(Notification).where(
                Notification.event_type == "application_status_changed",
                Notification.user_id == alice[1],
                Notification.channel == NotificationChannel.IN_APP,
            )
        ).all()
        assert len(in_app_notifs) == 3

    def test_failed_transition_enqueues_nothing(self, client, alice, officer, db):
        app_id = _submit_application(client, alice[0])

        client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "approved"},
            headers=officer[0],
        )

        notifs = db.scalars(
            select(Notification).where(
                Notification.event_type == "application_status_changed",
            )
        ).all()
        assert len(notifs) == 0

    def test_notification_sent_to_customer_not_officer(self, client, alice, officer, db):
        app_id = _submit_application(client, alice[0])
        client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "under_review"},
            headers=officer[0],
        )

        notifs = db.scalars(
            select(Notification).where(
                Notification.event_type == "application_status_changed",
            )
        ).all()
        for n in notifs:
            assert n.user_id == alice[1]


# --- Customer application detail with history ----------------------------------


class TestCustomerApplicationDetail:
    def test_owner_sees_detail_with_history(self, client, alice, officer, db):
        app_id = _submit_application(client, alice[0])

        client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "under_review"},
            headers=officer[0],
        )

        r = client.get(
            f"/api/loans/applications/{app_id}",
            headers=alice[0],
        )
        assert r.status_code == 200
        data = r.json()
        assert data["application_id"] == app_id
        assert len(data["history"]) == 1
        assert data["history"][0]["to_status"] == "under_review"

    def test_other_user_gets_404(self, client, alice, make_user, officer, db):
        app_id = _submit_application(client, alice[0])
        b_headers, _ = make_user()
        make_profile(client, b_headers, db, income="500000", credit_score=700)

        r = client.get(
            f"/api/loans/applications/{app_id}",
            headers=b_headers,
        )
        assert r.status_code == 404

    def test_nonexistent_gives_404(self, client, alice):
        r = client.get(
            "/api/loans/applications/99999",
            headers=alice[0],
        )
        assert r.status_code == 404

    def test_no_profile_gives_404(self, client, make_user):
        headers, _ = make_user()
        r = client.get(
            "/api/loans/applications/1",
            headers=headers,
        )
        assert r.status_code == 404


# --- Officer list with filter -------------------------------------------------


class TestOfficerListApplications:
    def test_lists_all_applications(self, client, alice, officer):
        _submit_application(client, alice[0])
        r = client.get(OFFICER_URL, headers=officer[0])
        assert r.status_code == 200
        assert len(r.json()) >= 1

    def test_filter_by_status(self, client, alice, officer):
        _submit_application(client, alice[0])

        r = client.get(f"{OFFICER_URL}?status=submitted", headers=officer[0])
        assert r.status_code == 200
        assert all(a["status"] == "submitted" for a in r.json())

        r = client.get(f"{OFFICER_URL}?status=approved", headers=officer[0])
        assert r.status_code == 200
        assert len(r.json()) == 0

    def test_response_includes_history(self, client, alice, officer):
        app_id = _submit_application(client, alice[0])
        client.patch(
            f"{OFFICER_URL}/{app_id}/status",
            json={"status": "under_review"},
            headers=officer[0],
        )

        r = client.get(OFFICER_URL, headers=officer[0])
        app_data = next(a for a in r.json() if a["application_id"] == app_id)
        assert len(app_data["history"]) == 1
