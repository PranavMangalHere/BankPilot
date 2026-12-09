"""Reusable DB queries and persistence helpers."""
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import LoanApplication, LoanProduct, LoanType, Profile, User
from app.utils.loan_limits import ACTIVE_STATUSES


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


# --- persistence ---------------------------------------------------------

def save[T](db: Session, instance: T) -> T:
    """Add, commit and refresh an instance (the one place routes commit)."""
    db.add(instance)
    db.commit()
    db.refresh(instance)
    return instance


# --- users ---------------------------------------------------------------

def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalars(select(User).where(User.email == email)).first()


def user_exists(db: Session, email: str, phone: str) -> bool:
    return (
        db.scalars(
            select(User.user_id).where((User.email == email) | (User.phone == phone))
        ).first()
        is not None
    )


# --- profiles ------------------------------------------------------------

def get_profile_by_id(db: Session, profile_id: int) -> Profile | None:
    return db.get(Profile, profile_id)


def get_profile_by_user_id(db: Session, user_id: int) -> Profile | None:
    return db.scalars(select(Profile).where(Profile.user_id == user_id)).first()


# --- loan applications -----------------------------------------------------

def get_applications_by_profile_id(
    db: Session, profile_id: int
) -> Sequence[LoanApplication]:
    return db.scalars(
        select(LoanApplication)
        .where(LoanApplication.profile_id == profile_id)
        .order_by(LoanApplication.created_at.desc())
    ).all()


def get_active_applications_by_profile(
    db: Session, profile_id: int
) -> Sequence[LoanApplication]:
    return db.scalars(
        select(LoanApplication)
        .options(joinedload(LoanApplication.product))
        .where(
            LoanApplication.profile_id == profile_id,
            LoanApplication.status.in_(ACTIVE_STATUSES),
        )
    ).all()
