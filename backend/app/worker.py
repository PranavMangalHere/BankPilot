"""Notification delivery worker.

Development mode: called inline after enqueue (no separate process).
Production mode: run `python -m app.worker` as a long-running process.
"""
import json
import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.notification import (
    Notification,
    NotificationChannel,
    NotificationStatus,
)
from app.utils.notification_templates import render_template
from app.utils.notifications import NotificationSender

logger = logging.getLogger("bankpilot.worker")

_BACKOFF_MINUTES =[1, 5, 30, 60, 120]


@dataclass
class DeliverResult:
    sent: int = 0
    failed: int = 0
    dead: int = 0


def deliver_due(
    db: Session,
    sender: NotificationSender,
    now: datetime | None = None,
) -> DeliverResult:
    """Pick up pending notifications whose next_attempt_at <= now and deliver them."""
    if now is None:
        now = datetime.now(UTC)

    due = db.scalars(
        select(Notification).where(
            Notification.status == NotificationStatus.PENDING,
            Notification.next_attempt_at <= now,
        )
    ).all()

    result = DeliverResult()

    for notification in due:
        payload = json.loads(notification.payload) if notification.payload else {}
        body = render_template(notification.template_key, payload)

        try:
            if notification.channel != NotificationChannel.IN_APP:
                sender.send(notification.user_id, notification.channel, body)
            notification.status = NotificationStatus.SENT
            notification.sent_at = now
            result.sent += 1
        except Exception as exc:
            notification.attempts += 1
            sanitized = str(exc)[:200]
            notification.last_error = sanitized

            if notification.attempts >= settings.NOTIFICATION_MAX_RETRIES:
                notification.status = NotificationStatus.DEAD
                result.dead += 1
            else:
                backoff_idx = min(notification.attempts - 1, len(_BACKOFF_MINUTES) - 1)
                notification.next_attempt_at = now + timedelta(minutes=_BACKOFF_MINUTES[backoff_idx])
                notification.status = NotificationStatus.FAILED
                result.failed += 1

    db.commit()
    return result


def _run_loop() -> None:
    """Long-running poll loop for production."""
    from app.database import SessionLocal
    from app.utils.notifications import LoggingSmsSender

    sms_sender = LoggingSmsSender()
    poll_seconds = settings.NOTIFICATION_WORKER_POLL_SECONDS

    logger.info("worker polling every %ss", poll_seconds)
    while True:
        with SessionLocal() as db:
            result = deliver_due(db, sms_sender)
            if result.sent or result.failed or result.dead:
                logger.info(
                    "worker sent=%s failed=%s dead=%s", result.sent, result.failed, result.dead
                )
        time.sleep(poll_seconds)


if __name__ == "__main__":
    from app.utils.logging_setup import configure_logging

    logging.basicConfig(level=logging.INFO)
    configure_logging()
    _run_loop()
