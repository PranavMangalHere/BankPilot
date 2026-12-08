"""Seed sample loan products. Run with: python -m app.seed_data"""
import json
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import LoanProduct, LoanType

LOAN_PRODUCTS = [
    {
        "product_code": "PL001",
        "product_name": "BankPilot Personal Loan",
        "loan_type": LoanType.PERSONAL,
        "description": "Flexible personal loan for any need",
        "min_amount": Decimal("50000"),
        "max_amount": Decimal("1000000"),
        "min_tenure_months": 12,
        "max_tenure_months": 60,
        "min_interest_rate": Decimal("9.5"),
        "max_interest_rate": Decimal("15.0"),
        "processing_fee": Decimal("0.5"),
        "min_credit_score": 650,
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
        "max_amount": Decimal("10000000"),
        "min_tenure_months": 60,
        "max_tenure_months": 300,
        "min_interest_rate": Decimal("7.0"),
        "max_interest_rate": Decimal("9.5"),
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
        "min_amount": Decimal("100000"),
        "max_amount": Decimal("2000000"),
        "min_tenure_months": 12,
        "max_tenure_months": 84,
        "min_interest_rate": Decimal("8.5"),
        "max_interest_rate": Decimal("12.0"),
        "processing_fee": Decimal("1.0"),
        "min_credit_score": 650,
        "min_annual_income": Decimal("300000"),
        "collateral_required": False,
        "documents_required": ["Income proof", "ID proof", "Vehicle details"],
    },
]


def seed_loan_products(db: Session) -> int:
    """Insert any missing sample products and return how many were added."""
    existing = set(db.scalars(select(LoanProduct.product_code)))
    new_products = [
        LoanProduct(**{**data, "documents_required": json.dumps(data["documents_required"])})
        for data in LOAN_PRODUCTS
        if data["product_code"] not in existing
    ]
    db.add_all(new_products)
    db.commit()
    return len(new_products)


def main() -> None:
    with SessionLocal() as db:
        added = seed_loan_products(db)
    if added:
        print(f"[OK] Seeded {added} loan products")
    else:
        print("[SKIP] Loan products already seeded")


if __name__ == "__main__":
    main()
