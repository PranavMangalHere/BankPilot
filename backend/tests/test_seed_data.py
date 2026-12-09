import json
from decimal import Decimal

from app.models import LoanProduct, LoanType
from app.seed_data import LOAN_PRODUCTS, seed_loan_products


def test_seeds_three_products(db):
    inserted, updated = seed_loan_products(db)
    assert inserted == 3
    assert updated == 0
    assert db.query(LoanProduct).count() == 3


def test_seeding_twice_does_not_duplicate(db):
    seed_loan_products(db)
    inserted, updated = seed_loan_products(db)
    assert inserted == 0
    assert updated == 0
    assert db.query(LoanProduct).count() == 3


def test_only_missing_products_are_added(db):
    seed_loan_products(db)
    db.query(LoanProduct).filter_by(product_code="AL001").delete()
    db.commit()

    inserted, updated = seed_loan_products(db)
    assert inserted == 1
    assert updated == 0
    assert db.query(LoanProduct).count() == 3


def test_upsert_updates_changed_values(db):
    seed_loan_products(db)
    pl = db.query(LoanProduct).filter_by(product_code="PL001").one()
    pl.max_amount = Decimal("1")
    db.commit()

    inserted, updated = seed_loan_products(db)
    assert inserted == 0
    assert updated == 1

    db.refresh(pl)
    assert pl.max_amount == Decimal("2000000")


def test_seeded_values_and_json_documents(db):
    seed_loan_products(db)
    home = db.query(LoanProduct).filter_by(product_code="HL001").one()

    assert home.loan_type == LoanType.HOME
    assert home.collateral_required is True
    assert home.max_amount == Decimal("50000000")
    assert "Property documents" in json.loads(home.documents_required)


def test_seed_source_data_is_not_mutated(db):
    seed_loan_products(db)
    assert isinstance(LOAN_PRODUCTS[0]["documents_required"], list)
