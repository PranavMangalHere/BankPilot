"""Notification enqueue — writes rows in the caller's transaction (outbox pattern).

In development mode, also delivers immediately via the worker.
"""
import json
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy.orm import Session

from app.config import settings
from app.models.notification import (
    Notification,
    NotificationChannel,
    NotificationStatus,
)

TRANSACTIONAL_EVENTS = frozenset({
    "otp_sent",
    "application_submitted",
    "application_status_changed",
    "booking_confirmed",
    "booking_cancelled",
})


class NotificationSender(Protocol):
    def send(self, user_id: int, channel: NotificationChannel, body: str) -> None: ...


class LoggingSmsSender:
    """Development-only SMS sender that logs instead of sending."""

    def __init__(self) -> None:
        if settings.ENVIRONMENT not in ("development", "testing"):
            raise RuntimeError(
                "LoggingSmsSender must not be used outside development/testing"
            )
        self.sent: list[dict] = []

    def send(self, user_id: int, channel: NotificationChannel, body: str) -> None:
        entry = {"user_id": user_id, "channel": channel.value, "body": body}
        self.sent.append(entry)


def enqueue(
    db: Session,
    user_id: int,
    event_type: str,
    template_key: str,
    payload: dict,
    channel: NotificationChannel = NotificationChannel.IN_APP,
) -> Notification:
    """Create a notification row. Does NOT commit — the caller's transaction owns it."""
    now = datetime.now(UTC)
    notification = Notification(
        user_id=user_id,
        event_type=event_type,
        channel=channel,
        template_key=template_key,
        payload=json.dumps(payload),
        status=(
            NotificationStatus.SENT
            if channel == NotificationChannel.IN_APP
            else NotificationStatus.PENDING
        ),
        next_attempt_at=now if channel != NotificationChannel.IN_APP else None,
        sent_at=now if channel == NotificationChannel.IN_APP else None,
    )
    db.add(notification)
    return notification


def enqueue_transactional(
    db: Session,
    user_id: int,
    event_type: str,
    template_key_prefix: str,
    payload: dict,
) -> list[Notification]:
    """Enqueue in-app (always) + SMS (if transactional) for a business event."""
    results = [
        enqueue(db, user_id, event_type, f"{template_key_prefix}_in_app", payload,
                NotificationChannel.IN_APP),
    ]
    if event_type in TRANSACTIONAL_EVENTS:
        results.append(
            enqueue(db, user_id, event_type, f"{template_key_prefix}_sms", payload,
                    NotificationChannel.SMS),
        )
    return results
