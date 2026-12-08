import pytest

from app.models import LoanProduct, LoanType
from app.seed_data import seed_loan_products
from app.utils.db_helpers import (
    get_all_active_products,
    get_product_by_id,
    get_products_by_type,
)


@pytest.fixture
def seeded(db):
    seed_loan_products(db)
    return db


def test_get_all_active_products(seeded):
    assert len(get_all_active_products(seeded)) == 3


def test_inactive_products_are_excluded(seeded):
    seeded.query(LoanProduct).filter_by(product_code="PL001").one().is_active = False
    seeded.commit()

    codes = {p.product_code for p in get_all_active_products(seeded)}
    assert codes == {"HL001", "AL001"}


def test_get_products_by_type(seeded):
    result = get_products_by_type(seeded, LoanType.HOME)
    assert [p.product_code for p in result] == ["HL001"]


def test_get_products_by_type_without_matches(seeded):
    assert list(get_products_by_type(seeded, LoanType.BUSINESS)) == []


def test_get_products_by_type_excludes_inactive(seeded):
    seeded.query(LoanProduct).filter_by(product_code="HL001").one().is_active = False
    seeded.commit()

    assert list(get_products_by_type(seeded, LoanType.HOME)) == []


def test_get_product_by_id(seeded):
    assert get_product_by_id(seeded, 1).product_code == "PL001"
    assert get_product_by_id(seeded, 999) is None
