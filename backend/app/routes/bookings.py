import json
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import ApplicationStatus, LoanApplication, User
from app.models.booking import Booking, BookingStatus
from app.models.branch import Branch
from app.models.officer import Officer
from app.models.time_slot import TimeSlot
from app.schemas.booking import BookingOut, BookingRequest
from app.utils.db_helpers import get_profile_by_user_id
from app.utils.audit import record as audit
from app.utils.notifications import enqueue_transactional
from app.utils.rate_limit import BOOKING, limit_by_user

router = APIRouter(prefix="/api/bookings", tags=["Bookings"])

BOOKABLE_STATUSES = frozenset({ApplicationStatus.SUBMITTED, ApplicationStatus.UNDER_REVIEW})


def _booking_out(booking: Booking, db: Session) -> BookingOut:
    slot = db.get(TimeSlot, booking.slot_id)
    officer = db.get(Officer, slot.officer_id)
    branch = db.get(Branch, officer.branch_id)
    app = db.get(LoanApplication, booking.application_id)
    product = app.product
    return BookingOut(
        booking_id=booking.booking_id,
        application_id=booking.application_id,
        application_code=app.application_code,
        loan_type=product.loan_type.value if product else "unknown",
        slot_id=booking.slot_id,
        officer_name=officer.full_name,
        branch_name=branch.name,
        starts_at=slot.starts_at,
        duration_minutes=slot.duration_minutes,
        status=booking.status,
        created_at=booking.created_at,
        cancelled_at=booking.cancelled_at,
    )


@router.post(
    "",
    response_model=BookingOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_by_user("booking", BOOKING))],
)
def create_booking(
    body: BookingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Create a profile first")

    application = db.scalars(
        select(LoanApplication).where(
            LoanApplication.application_id == body.application_id,
            LoanApplication.profile_id == profile.profile_id,
        )
    ).first()
    if application is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")

    if application.status not in BOOKABLE_STATUSES:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Cannot book against an application with status '{application.status.value}'",
        )

    existing_app_booking = db.scalars(
        select(Booking).where(
            Booking.application_id == body.application_id,
            Booking.status == BookingStatus.BOOKED,
        )
    ).first()
    if existing_app_booking is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Application already has an active booking")

    booked_count = len(
        db.scalars(
            select(Booking.booking_id).where(
                Booking.profile_id == profile.profile_id,
                Booking.status == BookingStatus.BOOKED,
            )
        ).all()
    )
    if booked_count >= settings.MAX_FUTURE_BOOKINGS_PER_PROFILE:
        raise HTTPException(status.HTTP_409_CONFLICT, "Booking limit reached")

    slot = db.get(TimeSlot, body.slot_id)
    if slot is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Slot not found")

    now = datetime.now(UTC)
    slot_time = slot.starts_at
    if slot_time.tzinfo is None:
        slot_time = slot_time.replace(tzinfo=UTC)
    if slot_time <= now:
        raise HTTPException(status.HTTP_409_CONFLICT, "Slot is in the past")

    if slot.is_booked:
        raise HTTPException(status.HTTP_409_CONFLICT, "Slot is already booked")

    slot.is_booked = True
    booking = Booking(
        profile_id=profile.profile_id,
        application_id=body.application_id,
        slot_id=body.slot_id,
        status=BookingStatus.BOOKED,
    )
    db.add(booking)
    db.flush()
    audit(db, current_user.user_id, "booking_create", "booking", booking.booking_id)

    officer = db.get(Officer, slot.officer_id)
    branch = db.get(Branch, officer.branch_id)
    slot_time_str = slot.starts_at.strftime("%d %b %Y at %H:%M")
    notif_payload = {
        "officer_name": officer.full_name,
        "branch_name": branch.name,
        "slot_time": slot_time_str,
        "application_code": application.application_code,
    }
    enqueue_transactional(
        db, current_user.user_id, "booking_confirmed",
        "booking_confirmed_customer", notif_payload,
    )
    officer_user_id = officer.user_id
    enqueue_transactional(
        db, officer_user_id, "booking_confirmed",
        "booking_confirmed_officer", notif_payload,
    )

    db.commit()
    db.refresh(booking)
    return _booking_out(booking, db)


@router.get("", response_model=list[BookingOut])
def list_my_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        return []

    bookings = db.scalars(
        select(Booking)
        .where(Booking.profile_id == profile.profile_id)
        .order_by(Booking.created_at.desc())
    ).all()
    return [_booking_out(b, db) for b in bookings]


@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")

    booking = db.scalars(
        select(Booking).where(
            Booking.booking_id == booking_id,
            Booking.profile_id == profile.profile_id,
        )
    ).first()
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")

    if booking.status != BookingStatus.BOOKED:
        raise HTTPException(status.HTTP_409_CONFLICT, "Booking is not active")

    slot = db.get(TimeSlot, booking.slot_id)
    now = datetime.now(UTC)
    slot_time = slot.starts_at
    if slot_time.tzinfo is None:
        slot_time = slot_time.replace(tzinfo=UTC)
    cutoff = slot_time - timedelta(hours=settings.BOOKING_CANCEL_CUTOFF_HOURS)
    if now >= cutoff:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Cannot cancel within {settings.BOOKING_CANCEL_CUTOFF_HOURS} hours of the appointment",
        )

    booking.status = BookingStatus.CANCELLED
    audit(db, current_user.user_id, "booking_cancel", "booking", booking.booking_id)
    booking.cancelled_at = now
    slot.is_booked = False

    officer = db.get(Officer, slot.officer_id)
    branch = db.get(Branch, officer.branch_id)
    application = db.get(LoanApplication, booking.application_id)
    slot_time_str = slot.starts_at.strftime("%d %b %Y at %H:%M")
    notif_payload = {
        "officer_name": officer.full_name,
        "branch_name": branch.name,
        "slot_time": slot_time_str,
        "application_code": application.application_code,
    }
    enqueue_transactional(
        db, current_user.user_id, "booking_cancelled",
        "booking_cancelled_customer", notif_payload,
    )
    enqueue_transactional(
        db, officer.user_id, "booking_cancelled",
        "booking_cancelled_officer", notif_payload,
    )

    db.commit()
    db.refresh(booking)
    return _booking_out(booking, db)
