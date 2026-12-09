"""Seed sample loan products and an officer account. Run with: python -m app.seed_data

The seed **upserts**: if a product_code already exists, its values are updated
to match the definitions below. This is intentional so that existing databases
pick up new ranges, rates and minimum-score changes.
"""
import json
import os
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import LoanProduct, LoanType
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


def main() -> None:
    with SessionLocal() as db:
        inserted, updated = seed_loan_products(db)
        officer_created = seed_officer_user(db)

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


if __name__ == "__main__":
    main()
