"""Notification inbox and preference routes."""
import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.models.notification import (
    Notification,
    NotificationChannel,
    NotificationPreference,
    NotificationStatus,
)
from app.schemas.notification import (
    NotificationListResponse,
    NotificationOut,
    PreferenceOut,
    PreferencesListResponse,
    PreferenceUpdate,
    UnreadCountResponse,
)
from app.utils.notification_templates import render_template

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


def _to_out(n: Notification) -> NotificationOut:
    payload = json.loads(n.payload) if n.payload else {}
    return NotificationOut(
        notification_id=n.notification_id,
        event_type=n.event_type,
        channel=n.channel,
        template_key=n.template_key,
        body=render_template(n.template_key, payload),
        status=n.status,
        read_at=n.read_at,
        created_at=n.created_at,
    )


@router.get("", response_model=NotificationListResponse)
def list_notifications(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    base = select(Notification).where(Notification.user_id == current_user.user_id)
    total = db.scalar(
        select(func.count()).select_from(base.subquery())
    )
    rows = db.scalars(
        base.order_by(Notification.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return NotificationListResponse(
        notifications=[_to_out(n) for n in rows],
        total=total or 0,
        page=page,
        page_size=page_size,
    )


@router.get("/unread-count", response_model=UnreadCountResponse)
def unread_count(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    count = db.scalar(
        select(func.count()).where(
            Notification.user_id == current_user.user_id,
            Notification.read_at.is_(None),
            Notification.status.in_([NotificationStatus.SENT, NotificationStatus.PENDING]),
        )
    )
    return UnreadCountResponse(unread_count=count or 0)


@router.post("/{notification_id}/read")
def mark_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notification = db.scalar(
        select(Notification).where(
            Notification.notification_id == notification_id,
            Notification.user_id == current_user.user_id,
        )
    )
    if notification is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    if notification.read_at is None:
        notification.read_at = datetime.now(UTC)
        db.commit()
    return {"status": "read"}


@router.post("/read-all")
def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    unread = db.scalars(
        select(Notification).where(
            Notification.user_id == current_user.user_id,
            Notification.read_at.is_(None),
        )
    ).all()
    now = datetime.now(UTC)
    for n in unread:
        n.read_at = now
    db.commit()
    return {"marked": len(unread)}


@router.get("/preferences", response_model=PreferencesListResponse)
def get_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = db.scalars(
        select(NotificationPreference).where(
            NotificationPreference.user_id == current_user.user_id,
        )
    ).all()
    return PreferencesListResponse(
        preferences=[
            PreferenceOut(event_type=p.event_type, channel=p.channel, enabled=p.enabled)
            for p in prefs
        ]
    )


@router.put("/preferences")
def update_preference(
    body: PreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = db.scalar(
        select(NotificationPreference).where(
            NotificationPreference.user_id == current_user.user_id,
            NotificationPreference.event_type == body.event_type,
            NotificationPreference.channel == body.channel,
        )
    )
    if pref is None:
        pref = NotificationPreference(
            user_id=current_user.user_id,
            event_type=body.event_type,
            channel=body.channel,
            enabled=body.enabled,
        )
        db.add(pref)
    else:
        pref.enabled = body.enabled
    db.commit()
    return {"status": "updated"}
