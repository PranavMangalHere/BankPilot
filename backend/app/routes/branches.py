import json
from urllib.parse import unquote

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.models.branch import Branch
from app.models.officer import Officer
from app.models.time_slot import TimeSlot
from app.schemas.booking import BranchOut, OfficerOut, SlotOut
from datetime import datetime, timedelta, timezone

router = APIRouter(prefix="/api", tags=["Branches"])


@router.get("/branches", response_model=list[BranchOut])
def list_branches(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    branches = db.scalars(
        select(Branch).where(Branch.is_active.is_(True)).order_by(Branch.name)
    ).all()
    return [
        BranchOut(
            branch_id=b.branch_id,
            branch_code=b.branch_code,
            name=b.name,
            city=b.city,
            address=b.address,
            phone=b.phone,
        )
        for b in branches
    ]


@router.get("/branches/{branch_id}/officers", response_model=list[OfficerOut])
def list_officers(
    branch_id: int,
    loan_type: str | None = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    officers = db.scalars(
        select(Officer).where(
            Officer.branch_id == branch_id,
            Officer.is_active.is_(True),
        )
    ).all()

    result = []
    for o in officers:
        specs = json.loads(o.specialisation) if o.specialisation else []
        result.append(OfficerOut(
            officer_id=o.officer_id,
            full_name=o.full_name,
            specialisation=specs,
            branch_id=o.branch_id,
        ))

    if loan_type:
        lt = loan_type.lower()
        result.sort(key=lambda o: lt not in [s.lower() for s in o.specialisation])

    return result


@router.get("/officers/{officer_id}/slots", response_model=list[SlotOut])
def list_free_slots(
    officer_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
    from_date: str | None = Query(None, alias="from"),
    to_date: str | None = Query(None, alias="to"),
):
    now = datetime.now(timezone.utc)
    try:
        start = datetime.fromisoformat(from_date) if from_date else now
        end = (
            datetime.fromisoformat(to_date)
            if to_date
            else now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=14)
        )
    except ValueError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid date; use ISO format")
    # Compare like with like (stored datetimes are naive UTC) and bound the window.
    start, end = (d.astimezone(timezone.utc).replace(tzinfo=None) if d.tzinfo else d for d in (start, end))
    if end < start or end - start > timedelta(days=62):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Date range must be 0-62 days")

    stmt = (
        select(TimeSlot)
        .where(
            TimeSlot.officer_id == officer_id,
            TimeSlot.is_booked.is_(False),
            TimeSlot.starts_at >= start,
            TimeSlot.starts_at <= end,
        )
        .order_by(TimeSlot.starts_at)
    )
    slots = db.scalars(stmt).all()
    return [
        SlotOut(
            slot_id=s.slot_id,
            officer_id=s.officer_id,
            starts_at=s.starts_at,
            duration_minutes=s.duration_minutes,
        )
        for s in slots
    ]
