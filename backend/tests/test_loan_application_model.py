from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import (
    ApplicationStatus,
    LoanApplication,
    LoanProduct,
    LoanType,
    Profile,
    User,
)


@pytest.fixture
def profile(db):
    user = User(email="a@b.com", phone="9990001111", password_hash="hash")
    user.profiles.append(Profile(first_name="Asha", last_name="Rao"))
    db.add(user)
    db.commit()
    return user.profiles[0]


@pytest.fixture
def product(db):
    p = LoanProduct(
        product_code="PL001",
        product_name="Personal Loan",
        loan_type=LoanType.PERSONAL,
        min_amount=Decimal("50000"),
        max_amount=Decimal("1000000"),
        min_tenure_months=12,
        max_tenure_months=60,
        min_interest_rate=Decimal("9.5"),
        max_interest_rate=Decimal("15.0"),
    )
    db.add(p)
    db.commit()
    return p


def make_application(**overrides) -> LoanApplication:
    data = dict(
        application_code="APP-0001",
        loan_amount_requested=Decimal("200000"),
        tenure_months_requested=24,
    )
    return LoanApplication(**{**data, **overrides})


def test_defaults_are_applied(db, profile):
    app = make_application(profile_id=profile.profile_id)
    db.add(app)
    db.commit()

    assert app.status == ApplicationStatus.DRAFT
    assert app.product_id is None and app.product is None
    assert app.submitted_date is None
    assert app.created_at is not None


def test_profile_applications_relationship_both_ways(db, profile):
    app = make_application()
    profile.applications.append(app)
    db.commit()

    assert app.profile is profile
    assert app.profile_id == profile.profile_id


def test_application_links_to_product(db, profile, product):
    app = make_application(profile_id=profile.profile_id, product=product)
    db.add(app)
    db.commit()

    assert app.product_id == product.product_id


def test_application_code_must_be_unique(db, profile):
    db.add(make_application(profile_id=profile.profile_id))
    db.commit()
    db.add(make_application(profile_id=profile.profile_id))
    with pytest.raises(IntegrityError):
        db.commit()


def test_profile_is_required(db):
    db.add(make_application())
    with pytest.raises(IntegrityError):
        db.commit()
