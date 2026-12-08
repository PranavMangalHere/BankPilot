"""Reusable column mixins shared by models."""
from datetime import UTC, datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped, mapped_column


def _now() -> datetime:
    return datetime.now(UTC)


class CreatedAtMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)


class TimestampMixin(CreatedAtMixin):
    """created_at + updated_at (auto-refreshed on UPDATE)."""

    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)
