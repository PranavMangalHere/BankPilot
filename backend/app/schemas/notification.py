from datetime import datetime

from pydantic import BaseModel

from app.models.notification import NotificationChannel, NotificationStatus


class NotificationOut(BaseModel):
    notification_id: int
    event_type: str
    channel: NotificationChannel
    template_key: str
    body: str
    status: NotificationStatus
    read_at: datetime | None
    created_at: datetime


class NotificationListResponse(BaseModel):
    notifications: list[NotificationOut]
    total: int
    page: int
    page_size: int


class UnreadCountResponse(BaseModel):
    unread_count: int


class PreferenceOut(BaseModel):
    event_type: str
    channel: NotificationChannel
    enabled: bool


class PreferenceUpdate(BaseModel):
    event_type: str
    channel: NotificationChannel
    enabled: bool


class PreferencesListResponse(BaseModel):
    preferences: list[PreferenceOut]
