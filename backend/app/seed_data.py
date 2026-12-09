"""Seed sample loan products, officer accounts, branches, and time slots.

Run with: python -m app.seed_data

The seed **upserts**: if a product_code already exists, its values are updated
to match the definitions below. This is intentional so that existing databases
pick up new ranges, rates and minimum-score changes.
"""
import json
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models import LoanProduct, LoanType
from app.models.branch import Branch
from app.models.officer import Officer
from app.models.time_slot import TimeSlot
from app.models.user import User, UserType

LOAN_PRODUCTS = [
    {
        "product_code": "PL001",
        "product_name": "BankPilot Personal Loan",
        "loan_type": LoanType.PERSONAL,
        "description": "Flexible personal loan for any need",
        "min_amount": Decimal("50000"),
        "max_amount": Decimal("2000000"),
        "min_tenure_months": 12,
        "max_tenure_months": 60,
        "min_interest_rate": Decimal("10.5"),
        "max_interest_rate": Decimal("18.0"),
        "processing_fee": Decimal("0.5"),
        "min_credit_score": 700,
        "min_annual_income": Decimal("300000"),
        "collateral_required": False,
        "documents_required": ["Salary slips", "Bank statements", "ID proof"],
    },
    {
        "product_code": "HL001",
        "product_name": "BankPilot Home Loan",
        "loan_type": LoanType.HOME,
        "description": "Home loan for property purchase or construction",
        "min_amount": Decimal("1000000"),
        "max_amount": Decimal("50000000"),
        "min_tenure_months": 60,
        "max_tenure_months": 300,
        "min_interest_rate": Decimal("8.5"),
        "max_interest_rate": Decimal("10.5"),
        "processing_fee": Decimal("0.5"),
        "min_credit_score": 700,
        "min_annual_income": Decimal("600000"),
        "collateral_required": True,
        "documents_required": ["Property documents", "Income proof", "ID proof"],
    },
    {
        "product_code": "AL001",
        "product_name": "BankPilot Auto Loan",
        "loan_type": LoanType.AUTO,
        "description": "Two-wheeler and four-wheeler loans",
        "min_amount": Decimal("50000"),
        "max_amount": Decimal("3000000"),
        "min_tenure_months": 12,
        "max_tenure_months": 84,
        "min_interest_rate": Decimal("8.75"),
        "max_interest_rate": Decimal("13.0"),
        "processing_fee": Decimal("1.0"),
        "min_credit_score": 650,
        "min_annual_income": Decimal("300000"),
        "collateral_required": False,
        "documents_required": ["Income proof", "ID proof", "Vehicle details"],
    },
]

_UPDATABLE_FIELDS = [
    "product_name", "loan_type", "description",
    "min_amount", "max_amount", "min_tenure_months", "max_tenure_months",
    "min_interest_rate", "max_interest_rate", "processing_fee",
    "min_credit_score", "min_annual_income", "collateral_required",
    "documents_required",
]


def seed_loan_products(db: Session) -> tuple[int, int]:
    """Upsert sample products. Returns (inserted, updated) counts."""
    existing = {
        p.product_code: p
        for p in db.scalars(select(LoanProduct)).all()
    }
    inserted = 0
    updated = 0

    for data in LOAN_PRODUCTS:
        docs_json = json.dumps(data["documents_required"])
        row_data = {**data, "documents_required": docs_json}

        product = existing.get(data["product_code"])
        if product is None:
            db.add(LoanProduct(**row_data))
            inserted += 1
        else:
            changed = False
            for field in _UPDATABLE_FIELDS:
                new_val = row_data[field]
                if getattr(product, field) != new_val:
                    setattr(product, field, new_val)
                    changed = True
            if changed:
                updated += 1

    db.commit()
    return inserted, updated


def seed_officer_user(db: Session) -> bool:
    """Create a default officer account if one does not exist.

    The password is read from OFFICER_SEED_PASSWORD (env), falling back to
    "Officer123" in development only.
    """
    existing = db.scalars(
        select(User).where(User.user_type == UserType.OFFICER)
    ).first()
    if existing is not None:
        return False

    password = os.environ.get("OFFICER_SEED_PASSWORD", "Officer123")
    from app.utils.auth import hash_password
    user = User(
        email="officer@bankpilot.com",
        phone="+919000000001",
        password_hash=hash_password(password),
        user_type=UserType.OFFICER,
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.commit()
    return True


BRANCHES = [
    {
        "branch_code": "MUM01",
        "name": "BankPilot Mumbai Central",
        "city": "Mumbai",
        "address": "42 MG Road, Fort, Mumbai 400001",
        "phone": "+912212345678",
    },
    {
        "branch_code": "BLR01",
        "name": "BankPilot Bangalore Koramangala",
        "city": "Bangalore",
        "address": "15 80 Feet Road, Koramangala, Bangalore 560034",
        "phone": "+918045678901",
    },
]

OFFICERS_SPEC = [
    {
        "branch_code": "MUM01",
        "full_name": "Rahul Sharma",
        "specialisation": ["home", "personal"],
        "email": "rahul.sharma@bankpilot.com",
        "phone": "+919000000002",
        "env_key": "OFFICER_RAHUL_PASSWORD",
    },
    {
        "branch_code": "MUM01",
        "full_name": "Priya Patel",
        "specialisation": ["auto", "personal"],
        "email": "priya.patel@bankpilot.com",
        "phone": "+919000000003",
        "env_key": "OFFICER_PRIYA_PASSWORD",
    },
    {
        "branch_code": "BLR01",
        "full_name": "Arjun Reddy",
        "specialisation": ["home", "auto"],
        "email": "arjun.reddy@bankpilot.com",
        "phone": "+919000000004",
        "env_key": "OFFICER_ARJUN_PASSWORD",
    },
    {
        "branch_code": "BLR01",
        "full_name": "Deepa Nair",
        "specialisation": ["personal", "home"],
        "email": "deepa.nair@bankpilot.com",
        "phone": "+919000000005",
        "env_key": "OFFICER_DEEPA_PASSWORD",
    },
]


def seed_branches(db: Session) -> int:
    """Create branches if they don't exist. Returns count created."""
    existing = {b.branch_code for b in db.scalars(select(Branch)).all()}
    created = 0
    for data in BRANCHES:
        if data["branch_code"] not in existing:
            db.add(Branch(**data))
            created += 1
    if created:
        db.commit()
    return created


def seed_officers(db: Session) -> int:
    """Create officer users and officer records if they don't exist."""
    from app.utils.auth import hash_password

    existing_emails = {u.email for u in db.scalars(select(User)).all()}
    branches = {b.branch_code: b.branch_id for b in db.scalars(select(Branch)).all()}
    created = 0

    for spec in OFFICERS_SPEC:
        if spec["email"] in existing_emails:
            continue
        password = os.environ.get(spec["env_key"], "Officer123")
        user = User(
            email=spec["email"],
            phone=spec["phone"],
            password_hash=hash_password(password),
            user_type=UserType.OFFICER,
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        db.flush()

        officer = Officer(
            user_id=user.user_id,
            branch_id=branches[spec["branch_code"]],
            full_name=spec["full_name"],
            specialisation=json.dumps(spec["specialisation"]),
        )
        db.add(officer)
        created += 1

    if created:
        db.commit()
    return created


def seed_time_slots(db: Session, from_date: datetime | None = None) -> int:
    """Generate 30-minute slots for every officer for the next 14 working days."""
    existing_count = db.scalar(select(TimeSlot.slot_id).limit(1))
    if existing_count is not None:
        return 0

    officers = db.scalars(select(Officer).where(Officer.is_active.is_(True))).all()
    if not officers:
        return 0

    start_hour = settings.OFFICER_WORK_START_HOUR
    end_hour = settings.OFFICER_WORK_END_HOUR
    slot_minutes = settings.BOOKING_SLOT_DURATION_MINUTES

    base = from_date or datetime.now(timezone.utc)
    today = base.replace(hour=0, minute=0, second=0, microsecond=0)

    created = 0
    working_days_found = 0
    day_offset = 0

    while working_days_found < 14:
        day = today + timedelta(days=day_offset)
        day_offset += 1
        if day.weekday() >= 5:
            continue
        working_days_found += 1

        for officer in officers:
            hour = start_hour
            minute = 0
            while hour < end_hour:
                slot_start = day.replace(hour=hour, minute=minute)
                db.add(TimeSlot(
                    officer_id=officer.officer_id,
                    starts_at=slot_start,
                    duration_minutes=slot_minutes,
                ))
                created += 1
                minute += slot_minutes
                if minute >= 60:
                    hour += minute // 60
                    minute = minute % 60

    db.commit()
    return created


def main() -> None:
    with SessionLocal() as db:
        inserted, updated = seed_loan_products(db)
        officer_created = seed_officer_user(db)
        branches_created = seed_branches(db)
        officers_created = seed_officers(db)
        slots_created = seed_time_slots(db)

    parts = []
    if inserted:
        parts.append(f"inserted {inserted}")
    if updated:
        parts.append(f"updated {updated}")
    if parts:
        print(f"[OK] Seeded loan products: {', '.join(parts)}")
    else:
        print("[SKIP] Loan products already up to date")

    if officer_created:
        print("[OK] Seeded officer account: officer@bankpilot.com")
    else:
        print("[SKIP] Officer account already exists")

    if branches_created:
        print(f"[OK] Seeded {branches_created} branches")
    else:
        print("[SKIP] Branches already exist")

    if officers_created:
        print(f"[OK] Seeded {officers_created} branch officers")
    else:
        print("[SKIP] Branch officers already exist")

    if slots_created:
        print(f"[OK] Seeded {slots_created} time slots")
    else:
        print("[SKIP] Time slots already exist")


if __name__ == "__main__":
    main()
