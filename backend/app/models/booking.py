import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.mixins import CreatedAtMixin


class BookingStatus(str, enum.Enum):
    BOOKED = "booked"
    CANCELLED = "cancelled"


class Booking(CreatedAtMixin, Base):
    __tablename__ = "bookings"

    booking_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.profile_id"))
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.application_id"))
    slot_id: Mapped[int] = mapped_column(ForeignKey("time_slots.slot_id"))
    status: Mapped[BookingStatus] = mapped_column(Enum(BookingStatus), default=BookingStatus.BOOKED)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
