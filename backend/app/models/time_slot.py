from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TimeSlot(Base):
    __tablename__ = "time_slots"
    __table_args__ = (
        UniqueConstraint("officer_id", "starts_at", name="uq_officer_starts_at"),
    )

    slot_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    officer_id: Mapped[int] = mapped_column(ForeignKey("officers.officer_id"))
    starts_at: Mapped[datetime] = mapped_column(DateTime)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=30)
    is_booked: Mapped[bool] = mapped_column(Boolean, default=False)
