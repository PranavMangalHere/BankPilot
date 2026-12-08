"""Reusable loan product queries."""
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import LoanProduct, LoanType


def get_all_active_products(db: Session) -> Sequence[LoanProduct]:
    return db.scalars(
        select(LoanProduct).where(LoanProduct.is_active.is_(True))
    ).all()


def get_products_by_type(db: Session, loan_type: LoanType) -> Sequence[LoanProduct]:
    return db.scalars(
        select(LoanProduct).where(
            LoanProduct.loan_type == loan_type,
            LoanProduct.is_active.is_(True),
        )
    ).all()


def get_product_by_id(db: Session, product_id: int) -> LoanProduct | None:
    return db.get(LoanProduct, product_id)
