import pytest

from app.models import LoanProduct
from app.seed_data import seed_loan_products


@pytest.fixture
def seeded(db):
    seed_loan_products(db)


def test_list_products(client, seeded):
    response = client.get("/api/products")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 3
    assert {p["product_code"] for p in body["products"]} == {"PL001", "HL001", "AL001"}


def test_list_is_empty_without_seed(client):
    assert client.get("/api/products").json() == {"count": 0, "products": []}


def test_list_hides_inactive_products(client, seeded, db):
    db.query(LoanProduct).filter_by(product_code="PL001").one().is_active = False
    db.commit()

    assert client.get("/api/products").json()["count"] == 2


def test_filter_by_loan_type(client, seeded):
    body = client.get("/api/products", params={"loan_type": "home"}).json()

    assert body["count"] == 1
    assert body["products"][0]["product_code"] == "HL001"


def test_invalid_loan_type_is_rejected(client, seeded):
    assert client.get("/api/products", params={"loan_type": "boat"}).status_code == 422


def test_get_product_returns_parsed_documents(client, seeded):
    response = client.get("/api/products/1")

    assert response.status_code == 200
    body = response.json()
    assert body["product_code"] == "PL001"
    assert body["loan_type"] == "personal"
    assert body["documents_required"] == ["Salary slips", "Bank statements", "ID proof"]


def test_unknown_product_returns_404(client, seeded):
    response = client.get("/api/products/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Product not found"}
