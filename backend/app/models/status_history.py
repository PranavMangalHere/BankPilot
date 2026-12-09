"""Audit trail for application status changes."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.loan_application import ApplicationStatus
from app.models.mixins import CreatedAtMixin


class StatusHistory(CreatedAtMixin, Base):
    __tablename__ = "application_status_history"

    history_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("loan_applications.application_id"), index=True
    )
    from_status: Mapped[ApplicationStatus] = mapped_column(Enum(ApplicationStatus))
    to_status: Mapped[ApplicationStatus] = mapped_column(Enum(ApplicationStatus))
    changed_by: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    note: Mapped[str | None] = mapped_column(Text)
