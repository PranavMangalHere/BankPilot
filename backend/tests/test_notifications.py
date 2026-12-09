"""Tests for the notification system: enqueue, worker, routes, ownership."""
import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models.notification import (
    Notification,
    NotificationChannel,
    NotificationStatus,
)
from app.utils.notifications import LoggingSmsSender, enqueue, enqueue_transactional
from app.worker import DeliverResult, deliver_due


# --- Helpers ---

def _make_user(make_user, client, db):
    headers, user_id = make_user()
    client.post(
        "/api/profiles/create",
        json={"first_name": "Test", "last_name": "User", "annual_income": "500000"},
        headers=headers,
    )
    return headers, user_id


# --- Enqueue tests ---

class TestEnqueue:
    def test_in_app_notification_is_sent_immediately(self, db):
        n = enqueue(db, 1, "test_event", "application_submitted_in_app",
                    {"application_code": "APP-123"}, NotificationChannel.IN_APP)
        db.commit()
        assert n.status == NotificationStatus.SENT
        assert n.sent_at is not None

    def test_sms_notification_starts_pending(self, db):
        n = enqueue(db, 1, "test_event", "otp_sent_sms",
                    {"code": "123456"}, NotificationChannel.SMS)
        db.commit()
        assert n.status == NotificationStatus.PENDING
        assert n.next_attempt_at is not None

    def test_rollback_removes_notification(self, db):
        enqueue(db, 1, "test_event", "application_submitted_in_app",
                {"application_code": "APP-X"}, NotificationChannel.IN_APP)
        db.rollback()
        count = db.scalar(select(Notification.notification_id))
        assert count is None

    def test_enqueue_transactional_creates_in_app_and_sms(self, db):
        results = enqueue_transactional(
            db, 1, "application_submitted", "application_submitted",
            {"application_code": "APP-456"},
        )
        db.commit()
        assert len(results) == 2
        channels = {n.channel for n in results}
        assert channels == {NotificationChannel.IN_APP, NotificationChannel.SMS}


# --- Worker tests ---

class TestWorker:
    def test_delivers_pending_sms(self, db):
        sender = LoggingSmsSender()
        enqueue(db, 1, "otp_sent", "otp_sent_sms", {"code": "111111"},
                NotificationChannel.SMS)
        db.commit()

        future = datetime.now(UTC) + timedelta(seconds=1)
        result = deliver_due(db, sender, future)
        assert result.sent == 1
        assert len(sender.sent) == 1
        assert "111111" in sender.sent[0]["body"]

    def test_failure_increments_attempts_and_sets_backoff(self, db):
        class FailingSender:
            def send(self, *a):
                raise ConnectionError("network down")

        enqueue(db, 1, "otp_sent", "otp_sent_sms", {"code": "222222"},
                NotificationChannel.SMS)
        db.commit()

        now = datetime.now(UTC) + timedelta(seconds=1)
        result = deliver_due(db, FailingSender(), now)
        assert result.failed == 1
        n = db.scalars(select(Notification)).first()
        assert n.attempts == 1
        assert n.status == NotificationStatus.FAILED
        assert n.next_attempt_at > now.replace(tzinfo=None)

    def test_fifth_failure_marks_dead(self, db):
        class FailingSender:
            def send(self, *a):
                raise ConnectionError("down")

        enqueue(db, 1, "otp_sent", "otp_sent_sms", {"code": "333333"},
                NotificationChannel.SMS)
        db.commit()

        now = datetime.now(UTC) + timedelta(seconds=1)
        for i in range(5):
            n = db.scalars(select(Notification)).first()
            n.status = NotificationStatus.PENDING
            n.next_attempt_at = now
            db.commit()
            deliver_due(db, FailingSender(), now)

        n = db.scalars(select(Notification)).first()
        assert n.status == NotificationStatus.DEAD
        assert n.attempts == 5

    def test_nothing_due_returns_zeros(self, db):
        sender = LoggingSmsSender()
        result = deliver_due(db, sender, datetime.now(UTC))
        assert result == DeliverResult()


# --- Route tests ---

class TestNotificationRoutes:
    def test_requires_auth(self, client):
        assert client.get("/api/notifications").status_code == 401
        assert client.get("/api/notifications/unread-count").status_code == 401

    def test_list_own_notifications(self, client, make_user, db):
        headers, user_id = _make_user(make_user, client, db)
        enqueue(db, user_id, "test", "application_submitted_in_app",
                {"application_code": "APP-X"}, NotificationChannel.IN_APP)
        db.commit()

        r = client.get("/api/notifications", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert data["total"] == 1
        assert data["notifications"][0]["event_type"] == "test"
        assert "APP-X" in data["notifications"][0]["body"]

    def test_unread_count(self, client, make_user, db):
        headers, user_id = _make_user(make_user, client, db)
        enqueue(db, user_id, "e1", "application_submitted_in_app",
                {"application_code": "A"}, NotificationChannel.IN_APP)
        enqueue(db, user_id, "e2", "application_submitted_in_app",
                {"application_code": "B"}, NotificationChannel.IN_APP)
        db.commit()

        r = client.get("/api/notifications/unread-count", headers=headers)
        assert r.status_code == 200
        assert r.json()["unread_count"] == 2

    def test_mark_read(self, client, make_user, db):
        headers, user_id = _make_user(make_user, client, db)
        n = enqueue(db, user_id, "e", "application_submitted_in_app",
                    {"application_code": "A"}, NotificationChannel.IN_APP)
        db.commit()
        db.refresh(n)

        r = client.post(f"/api/notifications/{n.notification_id}/read", headers=headers)
        assert r.status_code == 200

        r = client.get("/api/notifications/unread-count", headers=headers)
        assert r.json()["unread_count"] == 0

    def test_mark_read_other_user_404(self, client, make_user, db):
        _, user_a = _make_user(make_user, client, db)
        headers_b, _ = _make_user(make_user, client, db)
        n = enqueue(db, user_a, "e", "application_submitted_in_app",
                    {"application_code": "A"}, NotificationChannel.IN_APP)
        db.commit()
        db.refresh(n)

        r = client.post(f"/api/notifications/{n.notification_id}/read", headers=headers_b)
        assert r.status_code == 404

    def test_mark_all_read(self, client, make_user, db):
        headers, user_id = _make_user(make_user, client, db)
        for i in range(3):
            enqueue(db, user_id, f"e{i}", "application_submitted_in_app",
                    {"application_code": f"A{i}"}, NotificationChannel.IN_APP)
        db.commit()

        r = client.post("/api/notifications/read-all", headers=headers)
        assert r.status_code == 200
        assert r.json()["marked"] == 3

        r = client.get("/api/notifications/unread-count", headers=headers)
        assert r.json()["unread_count"] == 0

    def test_mark_all_read_only_own(self, client, make_user, db):
        headers_a, user_a = _make_user(make_user, client, db)
        headers_b, user_b = _make_user(make_user, client, db)
        enqueue(db, user_a, "e", "application_submitted_in_app",
                {"application_code": "A"}, NotificationChannel.IN_APP)
        enqueue(db, user_b, "e", "application_submitted_in_app",
                {"application_code": "B"}, NotificationChannel.IN_APP)
        db.commit()

        client.post("/api/notifications/read-all", headers=headers_a)

        r = client.get("/api/notifications/unread-count", headers=headers_b)
        assert r.json()["unread_count"] == 1


class TestPreferences:
    def test_get_and_update_preferences(self, client, make_user, db):
        headers, _ = _make_user(make_user, client, db)

        r = client.get("/api/notifications/preferences", headers=headers)
        assert r.status_code == 200
        assert r.json()["preferences"] == []

        r = client.put(
            "/api/notifications/preferences",
            json={"event_type": "booking_confirmed", "channel": "sms", "enabled": False},
            headers=headers,
        )
        assert r.status_code == 200

        r = client.get("/api/notifications/preferences", headers=headers)
        prefs = r.json()["preferences"]
        assert len(prefs) == 1
        assert prefs[0]["enabled"] is False


class TestLoggingSender:
    def test_refuses_outside_development(self, monkeypatch):
        from app.config import settings
        monkeypatch.setattr(settings, "ENVIRONMENT", "production")
        with pytest.raises(RuntimeError, match="must not be used"):
            LoggingSmsSender()
