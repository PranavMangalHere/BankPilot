"""Tools the chat assistant may invoke, plus the context it reasons over.

Every tool takes the authenticated `user` from the route handler. The LLM only
supplies validated arguments (a name plus ids); it can never choose whose data
is read, and arguments that try to (e.g. a `user_id` key) are ignored.
"""
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.loan_agent import product_to_state, profile_to_state
from app.config import settings
from app.models import ApplicationStatus, LoanApplication, Profile, User
from app.models.branch import Branch
from app.models.officer import Officer
from app.models.time_slot import TimeSlot
from app.schemas.booking import BookingRequest
from app.utils.db_helpers import (
    get_active_applications_by_profile,
    get_all_active_products,
    get_applications_by_profile_id,
)

OPEN_STATUSES = (ApplicationStatus.SUBMITTED, ApplicationStatus.UNDER_REVIEW)
MAX_LISTED = 6


# --- context ---------------------------------------------------------------

def build_context(db: Session, profile: Profile) -> dict:
    """Everything the assistant may know about the customer, read silently."""
    products = [product_to_state(p) for p in get_all_active_products(db)]
    active = get_active_applications_by_profile(db, profile.profile_id)
    active_loans = [
        {"loan_type": a.product.loan_type.value, "amount": float(a.loan_amount_requested)}
        for a in active
        if a.product is not None
    ]
    income = float(profile.annual_income) if profile.annual_income is not None else None
    headroom = None
    if income is not None:
        headroom = settings.MAX_EXPOSURE_TO_INCOME_MULTIPLE * income - sum(
            a["amount"] for a in active_loans
        )
    apps = get_applications_by_profile_id(db, profile.profile_id)
    return {
        "profile": profile_to_state(profile),
        "products": products,
        "available_types": sorted({p["loan_type"] for p in products}),
        "active_types": sorted({a["loan_type"] for a in active_loans}),
        "headroom": headroom,
        "applications": [
            {
                "application_id": a.application_id,
                "application_code": a.application_code,
                "product_name": a.product.product_name if a.product else None,
                "amount": float(a.loan_amount_requested),
                "status": a.status.value,
            }
            for a in apps[:MAX_LISTED]
        ],
    }


# --- tool argument models (extra keys such as user_id are ignored) ---------

class NoArgs(BaseModel):
    pass


class SlotsArgs(BaseModel):
    officer_id: int = Field(gt=0)


class BookArgs(BaseModel):
    application_id: int = Field(gt=0)
    slot_id: int = Field(gt=0)


class CancelArgs(BaseModel):
    booking_id: int = Field(gt=0)


TOOL_ARGS: dict[str, type[BaseModel]] = {
    "check_applications": NoArgs,
    "list_branches": NoArgs,
    "list_slots": SlotsArgs,
    "book_slot": BookArgs,
    "cancel_booking": CancelArgs,
}
CONFIRM_TOOLS = frozenset({"book_slot", "cancel_booking"})


@dataclass
class ToolOutcome:
    message: str
    needs_confirmation: bool = False


ToolRunner = Callable[[str, dict, bool], ToolOutcome]


def _fmt_time(dt: datetime) -> str:
    return dt.strftime("%d %b %Y at %H:%M")


# --- individual tools --------------------------------------------------------

def check_applications(db: Session, profile: Profile) -> ToolOutcome:
    apps = get_applications_by_profile_id(db, profile.profile_id)
    if not apps:
        return ToolOutcome("You have no loan applications yet.")
    lines = [
        f"{a.application_code}: {a.product.product_name if a.product else 'loan'}, "
        f"₹{a.loan_amount_requested:,.0f}, status {a.status.value.replace('_', ' ')}"
        for a in apps[:MAX_LISTED]
    ]
    return ToolOutcome("Your applications:\n" + "\n".join(lines))


def list_branches(db: Session) -> ToolOutcome:
    branches = db.scalars(select(Branch).where(Branch.is_active.is_(True)).order_by(Branch.name)).all()
    if not branches:
        return ToolOutcome("No branches are available right now.")
    lines = []
    for b in branches:
        officers = db.scalars(
            select(Officer).where(Officer.branch_id == b.branch_id, Officer.is_active.is_(True))
        ).all()
        names = ", ".join(f"{o.full_name} (officer {o.officer_id})" for o in officers)
        lines.append(f"{b.name}, {b.city}: {names or 'no officers'}")
    return ToolOutcome("Branches and officers:\n" + "\n".join(lines))


def list_slots(db: Session, args: SlotsArgs) -> ToolOutcome:
    officer = db.get(Officer, args.officer_id)
    if officer is None or not officer.is_active:
        return ToolOutcome("I couldn't find that officer.")
    now = datetime.now(UTC)
    slots = db.scalars(
        select(TimeSlot)
        .where(
            TimeSlot.officer_id == officer.officer_id,
            TimeSlot.is_booked.is_(False),
            TimeSlot.starts_at >= now.replace(tzinfo=None),
            TimeSlot.starts_at <= (now + timedelta(days=14)).replace(tzinfo=None),
        )
        .order_by(TimeSlot.starts_at)
        .limit(MAX_LISTED)
    ).all()
    if not slots:
        return ToolOutcome(f"{officer.full_name} has no free slots in the next two weeks.")
    lines = [f"slot {s.slot_id}: {_fmt_time(s.starts_at)}" for s in slots]
    return ToolOutcome(f"Next free slots with {officer.full_name}:\n" + "\n".join(lines))


def _http_message(exc: HTTPException) -> ToolOutcome:
    return ToolOutcome(str(exc.detail))


def book_slot(db: Session, user: User, profile: Profile, args: BookArgs, confirmed: bool) -> ToolOutcome:
    from app.routes.bookings import create_booking  # local: avoid import cycle at startup

    open_apps = db.scalars(
        select(LoanApplication).where(
            LoanApplication.profile_id == profile.profile_id,
            LoanApplication.status.in_(OPEN_STATUSES),
        )
    ).all()
    if not open_apps:
        return ToolOutcome("Apply first, then I can help you book a consultation.")

    app = next((a for a in open_apps if a.application_id == args.application_id), None)
    if app is None:
        return ToolOutcome("That application isn't open for booking (it must be submitted or under review).")
    slot = db.get(TimeSlot, args.slot_id)
    if slot is None or slot.is_booked:
        return ToolOutcome("That slot isn't available. Ask me to list the free slots again.")

    if not confirmed:
        officer = db.get(Officer, slot.officer_id)
        branch = db.get(Branch, officer.branch_id)
        return ToolOutcome(
            f"Book {officer.full_name} at {branch.name} on {_fmt_time(slot.starts_at)} "
            f"for application {app.application_code}? Reply yes to confirm.",
            needs_confirmation=True,
        )
    try:
        booking = create_booking(
            BookingRequest(application_id=args.application_id, slot_id=args.slot_id), user, db
        )
    except HTTPException as exc:
        return _http_message(exc)
    return ToolOutcome(
        f"Booked: {booking.officer_name} at {booking.branch_name} on "
        f"{_fmt_time(booking.starts_at)} for {booking.application_code}."
    )


def cancel_booking(db: Session, user: User, profile: Profile, args: CancelArgs, confirmed: bool) -> ToolOutcome:
    from app.routes.bookings import cancel_booking as cancel_route
    from app.models.booking import Booking

    booking = db.scalars(
        select(Booking).where(
            Booking.booking_id == args.booking_id, Booking.profile_id == profile.profile_id
        )
    ).first()
    if booking is None:
        return ToolOutcome("I couldn't find that booking.")
    if not confirmed:
        slot = db.get(TimeSlot, booking.slot_id)
        return ToolOutcome(
            f"Cancel your appointment on {_fmt_time(slot.starts_at)}? Reply yes to confirm.",
            needs_confirmation=True,
        )
    try:
        result = cancel_route(args.booking_id, user, db)
    except HTTPException as exc:
        return _http_message(exc)
    return ToolOutcome(f"Cancelled your appointment on {_fmt_time(result.starts_at)}.")


# --- dispatcher ---------------------------------------------------------------

def make_tool_runner(db: Session, user: User, profile: Profile) -> ToolRunner:
    """Bind tools to the token's user. `user` is never read from tool arguments."""

    def run(name: str, raw_args: dict, confirmed: bool = False) -> ToolOutcome:
        model = TOOL_ARGS.get(name)
        if model is None:
            return ToolOutcome("I can't do that.")
        try:
            args = model.model_validate(raw_args if isinstance(raw_args, dict) else {})
        except ValidationError:
            return ToolOutcome("I need a valid id for that. Could you tell me which one?")

        if name == "check_applications":
            return check_applications(db, profile)
        if name == "list_branches":
            return list_branches(db)
        if name == "list_slots":
            return list_slots(db, args)
        if name == "book_slot":
            return book_slot(db, user, profile, args, confirmed)
        return cancel_booking(db, user, profile, args, confirmed)

    return run


def normalised_call(name: str, raw_args: dict) -> str | None:
    """Canonical key for a validated tool call (used to match a pending confirmation)."""
    model = TOOL_ARGS.get(name)
    if model is None:
        return None
    try:
        args = model.model_validate(raw_args if isinstance(raw_args, dict) else {})
    except ValidationError:
        return None
    return f"{name}:{sorted(args.model_dump().items())}"

