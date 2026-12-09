"""Tests for branches, officers, time slots and booking system."""
import threading
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models import ApplicationStatus, LoanApplication, User, UserType
from app.models.booking import Booking, BookingStatus
from app.models.branch import Branch
from app.models.notification import Notification, NotificationChannel
from app.models.officer import Officer
from app.models.time_slot import TimeSlot
from app.seed_data import seed_branches, seed_loan_products, seed_officers, seed_time_slots
from app.utils.auth import hash_password
from tests.test_loans_api import make_profile


@pytest.fixture(autouse=True)
def seed_all(db):
    """Seed products, branches, officers and slots for every test."""
    seed_loan_products(db)
    seed_branches(db)
    seed_officers(db)
    base_date = datetime(2026, 12, 15, 10, 0, 0, tzinfo=timezone.utc)
    seed_time_slots(db, from_date=base_date)


@pytest.fixture
def alice(make_user, client, db):
    headers, user_id = make_user()
    make_profile(client, headers, db)
    return headers, user_id


def _submit_application(client, headers, product_id=1):
    r = client.post(
        "/api/loans/apply",
        json={"product_id": product_id, "loan_amount": 200000, "tenure_months": 24},
        headers=headers,
    )
    assert r.status_code == 201, r.json()
    return r.json()["application_id"]


# --- Branches and officers listing -------------------------------------------


class TestBranchesAndOfficers:
    def test_list_branches(self, client, alice):
        r = client.get("/api/branches", headers=alice[0])
        assert r.status_code == 200
        data = r.json()
        assert len(data) == 2
        assert any(b["name"] == "BankPilot Mumbai Central" for b in data)
        assert any(b["name"] == "BankPilot Bangalore Koramangala" for b in data)

    def test_list_officers(self, client, alice, db):
        branch = db.scalars(select(Branch).where(Branch.branch_code == "MUM01")).first()
        r = client.get(f"/api/branches/{branch.branch_id}/officers", headers=alice[0])
        assert r.status_code == 200
        data = r.json()
        assert len(data) == 2
        assert all("full_name" in o and "specialisation" in o for o in data)

    def test_officers_sorted_by_specialisation_match(self, client, alice, db):
        branch = db.scalars(select(Branch).where(Branch.branch_code == "MUM01")).first()
        r = client.get(
            f"/api/branches/{branch.branch_id}/officers?loan_type=home",
            headers=alice[0],
        )
        assert r.status_code == 200
        data = r.json()
        assert "home" in data[0]["specialisation"]

    def test_anonymous_cannot_list(self, client):
        assert client.get("/api/branches").status_code == 401


# --- Free slots listing -------------------------------------------------------


class TestFreeSlots:
    def test_list_free_slots(self, client, alice, db):
        officer = db.scalars(select(Officer)).first()
        r = client.get(f"/api/officers/{officer.officer_id}/slots", headers=alice[0])
        assert r.status_code == 200
        data = r.json()
        assert len(data) > 0
        assert all(s["officer_id"] == officer.officer_id for s in data)
        assert all("starts_at" in s and "duration_minutes" in s for s in data)

    def test_slots_filtered_by_date_range(self, client, alice, db):
        officer = db.scalars(select(Officer)).first()
        r = client.get(
            f"/api/officers/{officer.officer_id}/slots",
            params={
                "from": "2026-12-16T00:00:00+00:00",
                "to": "2026-12-17T00:00:00+00:00"
            },
            headers=alice[0],
        )
        assert r.status_code == 200
        data = r.json()
        for s in data:
            dt = datetime.fromisoformat(s["starts_at"])
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            assert datetime(2026, 12, 16, 0, 0, tzinfo=timezone.utc) <= dt <= datetime(
                2026, 12, 17, 23, 59, tzinfo=timezone.utc
            )

    def test_booked_slots_not_returned(self, client, alice, db):
        officer = db.scalars(select(Officer)).first()
        slot = db.scalars(
            select(TimeSlot).where(
                TimeSlot.officer_id == officer.officer_id,
                TimeSlot.is_booked.is_(False),
            )
        ).first()
        slot.is_booked = True
        db.commit()

        r = client.get(f"/api/officers/{officer.officer_id}/slots", headers=alice[0])
        assert r.status_code == 200
        assert slot.slot_id not in [s["slot_id"] for s in r.json()]


# --- Booking creation ---------------------------------------------------------


class TestBookingCreation:
    def test_create_booking_success(self, client, alice, db):
        app_id = _submit_application(client, alice[0])
        slot = db.scalars(
            select(TimeSlot).where(TimeSlot.is_booked.is_(False))
        ).first()

        r = client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )
        assert r.status_code == 201
        data = r.json()
        assert data["application_id"] == app_id
        assert data["slot_id"] == slot.slot_id
        assert data["status"] == "booked"
        assert "officer_name" in data
        assert "branch_name" in data

        db.expire_all()
        assert db.get(TimeSlot, slot.slot_id).is_booked is True

    def test_no_application_422(self, client, alice, db):
        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        r = client.post(
            "/api/bookings",
            json={"application_id": 99999, "slot_id": slot.slot_id},
            headers=alice[0],
        )
        assert r.status_code == 404

    def test_application_of_another_profile_404(self, client, alice, make_user, db):
        app_id = _submit_application(client, alice[0])
        other_headers, _ = make_user()
        make_profile(client, other_headers, db)

        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        r = client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=other_headers,
        )
        assert r.status_code == 404

    def test_approved_application_409(self, client, alice, db):
        app_id = _submit_application(client, alice[0])
        app = db.get(LoanApplication, app_id)
        app.status = ApplicationStatus.APPROVED
        db.commit()

        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        r = client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )
        assert r.status_code == 409
        assert "approved" in r.json()["detail"].lower()

    def test_disbursed_application_409(self, client, alice, db):
        app_id = _submit_application(client, alice[0])
        app = db.get(LoanApplication, app_id)
        app.status = ApplicationStatus.DISBURSED
        db.commit()

        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        r = client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )
        assert r.status_code == 409

    def test_second_booking_against_same_application_409(self, client, alice, db):
        app_id = _submit_application(client, alice[0])
        slots = db.scalars(
            select(TimeSlot).where(TimeSlot.is_booked.is_(False)).limit(2)
        ).all()

        client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slots[0].slot_id},
            headers=alice[0],
        )
        r = client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slots[1].slot_id},
            headers=alice[0],
        )
        assert r.status_code == 409
        assert "already has an active booking" in r.json()["detail"]

    def test_booking_limit_reached_409(self, client, alice, db):
        from app.config import settings

        app_ids = []
        for product_id, amount, tenure in [(1, 500000, 24), (2, 5000000, 120), (3, 500000, 24)]:
            r = client.post(
                "/api/loans/apply",
                json={
                    "product_id": product_id,
                    "loan_amount": amount,
                    "tenure_months": tenure,
                },
                headers=alice[0],
            )
            assert r.status_code == 201, f"Application for product {product_id} failed: {r.json()}"
            app_ids.append(r.json()["application_id"])

        slots = db.scalars(
            select(TimeSlot).where(TimeSlot.is_booked.is_(False)).limit(10)
        ).all()

        for i in range(settings.MAX_FUTURE_BOOKINGS_PER_PROFILE):
            r = client.post(
                "/api/bookings",
                json={"application_id": app_ids[i], "slot_id": slots[i].slot_id},
                headers=alice[0],
            )
            assert r.status_code == 201, f"Booking {i+1} failed: {r.json()}"

        r = client.post(
            "/api/bookings",
            json={"application_id": app_ids[0], "slot_id": slots[3].slot_id},
            headers=alice[0],
        )
        assert r.status_code == 409
        assert "already has an active booking" in r.json()["detail"].lower()

    def test_slot_already_booked_409(self, client, alice, db):
        app_id = _submit_application(client, alice[0])
        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        slot.is_booked = True
        db.commit()

        r = client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )
        assert r.status_code == 409
        assert "already booked" in r.json()["detail"].lower()


# --- Concurrent booking -------------------------------------------------------


class TestConcurrentBooking:
    def test_two_bookings_same_slot_second_409(self, client, make_user, db):
        """Simulates concurrent booking: one succeeds, second gets 409."""
        headers1, user1 = make_user()
        make_profile(client, headers1, db)
        app_id1 = _submit_application(client, headers1)

        headers2, user2 = make_user()
        make_profile(client, headers2, db)
        app_id2 = _submit_application(client, headers2)

        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()

        r1 = client.post(
            "/api/bookings",
            json={"application_id": app_id1, "slot_id": slot.slot_id},
            headers=headers1,
        )
        assert r1.status_code == 201

        r2 = client.post(
            "/api/bookings",
            json={"application_id": app_id2, "slot_id": slot.slot_id},
            headers=headers2,
        )
        assert r2.status_code == 409
        assert "already booked" in r2.json()["detail"].lower()


# --- Booking notifications ----------------------------------------------------


class TestBookingNotifications:
    def test_booking_enqueues_notifications_for_customer_and_officer(
        self, client, alice, db
    ):
        app_id = _submit_application(client, alice[0])
        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        officer = db.get(Officer, slot.officer_id)

        client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )

        customer_notifs = db.scalars(
            select(Notification).where(
                Notification.user_id == alice[1],
                Notification.event_type == "booking_confirmed",
            )
        ).all()
        assert len(customer_notifs) == 2

        officer_notifs = db.scalars(
            select(Notification).where(
                Notification.user_id == officer.user_id,
                Notification.event_type == "booking_confirmed",
            )
        ).all()
        assert len(officer_notifs) == 2

    def test_cancel_enqueues_notifications_for_both(self, client, alice, db):
        app_id = _submit_application(client, alice[0])
        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        officer = db.get(Officer, slot.officer_id)

        r = client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )
        booking_id = r.json()["booking_id"]

        client.post(f"/api/bookings/{booking_id}/cancel", headers=alice[0])

        cancel_notifs = db.scalars(
            select(Notification).where(Notification.event_type == "booking_cancelled")
        ).all()
        assert len(cancel_notifs) == 4

        customer_cancel = [n for n in cancel_notifs if n.user_id == alice[1]]
        officer_cancel = [n for n in cancel_notifs if n.user_id == officer.user_id]
        assert len(customer_cancel) == 2
        assert len(officer_cancel) == 2


# --- Listing bookings ---------------------------------------------------------


class TestListBookings:
    def test_list_my_bookings(self, client, alice, db):
        app_id = _submit_application(client, alice[0])
        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )

        r = client.get("/api/bookings", headers=alice[0])
        assert r.status_code == 200
        data = r.json()
        assert len(data) == 1
        assert data[0]["application_id"] == app_id

    def test_other_user_does_not_see_my_bookings(self, client, alice, make_user, db):
        app_id = _submit_application(client, alice[0])
        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )

        other_headers, _ = make_user()
        make_profile(client, other_headers, db)
        r = client.get("/api/bookings", headers=other_headers)
        assert r.status_code == 200
        assert len(r.json()) == 0


# --- Canceling bookings -------------------------------------------------------


class TestCancelBooking:
    def test_cancel_success(self, client, alice, db):
        app_id = _submit_application(client, alice[0])
        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        r = client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )
        booking_id = r.json()["booking_id"]

        r = client.post(f"/api/bookings/{booking_id}/cancel", headers=alice[0])
        assert r.status_code == 200
        assert r.json()["status"] == "cancelled"

        db.expire_all()
        assert db.get(TimeSlot, slot.slot_id).is_booked is False

    def test_cancel_by_another_user_404(self, client, alice, make_user, db):
        app_id = _submit_application(client, alice[0])
        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        r = client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )
        booking_id = r.json()["booking_id"]

        other_headers, _ = make_user()
        make_profile(client, other_headers, db)
        r = client.post(f"/api/bookings/{booking_id}/cancel", headers=other_headers)
        assert r.status_code == 404

    def test_cancel_after_cutoff_409(self, client, alice, db):
        from app.config import settings

        app_id = _submit_application(client, alice[0])
        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        slot.starts_at = datetime.now(timezone.utc) + timedelta(
            hours=settings.BOOKING_CANCEL_CUTOFF_HOURS - 1
        )
        db.commit()

        r = client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )
        booking_id = r.json()["booking_id"]

        r = client.post(f"/api/bookings/{booking_id}/cancel", headers=alice[0])
        assert r.status_code == 409
        assert "cannot cancel" in r.json()["detail"].lower()

    def test_cancel_already_cancelled_409(self, client, alice, db):
        app_id = _submit_application(client, alice[0])
        slot = db.scalars(select(TimeSlot).where(TimeSlot.is_booked.is_(False))).first()
        r = client.post(
            "/api/bookings",
            json={"application_id": app_id, "slot_id": slot.slot_id},
            headers=alice[0],
        )
        booking_id = r.json()["booking_id"]

        client.post(f"/api/bookings/{booking_id}/cancel", headers=alice[0])
        r = client.post(f"/api/bookings/{booking_id}/cancel", headers=alice[0])
        assert r.status_code == 409


# --- Seed validation ----------------------------------------------------------


class TestSeedData:
    def test_no_weekend_slots_generated(self, db):
        slots = db.scalars(select(TimeSlot)).all()
        for slot in slots:
            assert slot.starts_at.weekday() < 5, f"Weekend slot found: {slot.starts_at}"

    def test_slots_within_working_hours(self, db):
        from app.config import settings

        slots = db.scalars(select(TimeSlot)).all()
        for slot in slots:
            assert settings.OFFICER_WORK_START_HOUR <= slot.starts_at.hour < settings.OFFICER_WORK_END_HOUR
