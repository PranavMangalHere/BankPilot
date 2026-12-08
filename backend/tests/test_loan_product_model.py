import json
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import LoanProduct, LoanType


def make_product(**overrides) -> LoanProduct:
    data = dict(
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
    return LoanProduct(**{**data, **overrides})


def test_defaults_are_applied(db):
    product = make_product()
    db.add(product)
    db.commit()

    assert product.product_id is not None
    assert product.min_credit_score == 600
    assert product.collateral_required is False
    assert product.is_active is True
    assert product.processing_fee is None
    assert product.created_at is not None


def test_decimal_precision_round_trips(db):
    db.add(make_product(min_interest_rate=Decimal("9.50")))
    db.commit()
    db.expire_all()

    assert db.query(LoanProduct).one().min_interest_rate == Decimal("9.50")


def test_product_code_must_be_unique(db):
    db.add(make_product())
    db.commit()
    db.add(make_product(product_name="Other"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_loan_type_is_required(db):
    db.add(make_product(loan_type=None))
    with pytest.raises(IntegrityError):
        db.commit()


def test_documents_required_stores_json_text(db):
    docs = ["ID proof", "Bank statements"]
    db.add(make_product(documents_required=json.dumps(docs)))
    db.commit()

    assert json.loads(db.query(LoanProduct).one().documents_required) == docs
