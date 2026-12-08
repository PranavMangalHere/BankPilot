from datetime import timedelta

import pytest

from app.utils.auth import create_access_token

SIGNUP = {"email": "Jane@Example.com", "phone": "+919876543210", "password": "Secret123"}


@pytest.fixture
def registered(client):
    return client.post("/api/auth/signup", json=SIGNUP)


def login(client, **overrides):
    body = {"email": SIGNUP["email"], "password": SIGNUP["password"]} | overrides
    return client.post("/api/auth/login", json=body)


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


class TestSignup:
    def test_creates_user_without_leaking_hash(self, registered):
        assert registered.status_code == 201
        data = registered.json()
        assert data["email"] == "jane@example.com"  # normalized
        assert data["user_type"] == "customer"
        assert "password" not in data and "password_hash" not in data

    def test_password_is_hashed_in_db(self, registered, db):
        from app.models import User

        assert db.query(User).one().password_hash != SIGNUP["password"]

    def test_duplicate_email_case_insensitive(self, client, registered):
        r = client.post(
            "/api/auth/signup",
            json=SIGNUP | {"email": "JANE@example.com", "phone": "+911111111111"},
        )
        assert r.status_code == 409

    def test_duplicate_phone(self, client, registered):
        r = client.post("/api/auth/signup", json=SIGNUP | {"email": "other@example.com"})
        assert r.status_code == 409

    @pytest.mark.parametrize(
        "override",
        [
            {"email": "not-an-email"},
            {"phone": "abc"},
            {"password": "short"},
            {"password": "x" * 73},
        ],
    )
    def test_validation_errors(self, client, override):
        assert client.post("/api/auth/signup", json=SIGNUP | override).status_code == 422

    def test_query_params_are_not_accepted(self, client):
        r = client.post("/api/auth/signup?email=a@b.com&phone=123&password=secret123")
        assert r.status_code == 422


class TestLogin:
    def test_returns_bearer_token(self, client, registered):
        r = login(client)
        assert r.status_code == 200
        assert r.json()["token_type"] == "bearer"
        assert r.json()["access_token"]

    def test_email_case_insensitive(self, client, registered):
        assert login(client, email="JANE@EXAMPLE.COM").status_code == 200

    def test_wrong_password_and_unknown_user_look_identical(self, client, registered):
        wrong = login(client, password="Wrong-password")
        unknown = login(client, email="ghost@example.com")
        assert wrong.status_code == unknown.status_code == 401
        assert wrong.json() == unknown.json()

    def test_inactive_user_cannot_login(self, client, registered, db):
        from app.models import User

        db.query(User).one().is_active = False
        db.commit()
        assert login(client).status_code == 401


class TestCurrentUser:
    def test_full_flow(self, client, registered):
        token = login(client).json()["access_token"]
        r = client.get("/api/auth/me", headers=auth_header(token))
        assert r.status_code == 200
        assert r.json()["email"] == "jane@example.com"

    def test_missing_token(self, client):
        assert client.get("/api/auth/me").status_code == 401

    def test_garbage_token(self, client):
        assert client.get("/api/auth/me", headers=auth_header("junk")).status_code == 401

    def test_expired_token(self, client, registered):
        token = create_access_token(registered.json()["user_id"], timedelta(seconds=-1))
        assert client.get("/api/auth/me", headers=auth_header(token)).status_code == 401

    def test_token_for_deleted_user(self, client):
        assert client.get("/api/auth/me", headers=auth_header(create_access_token(999))).status_code == 401

    def test_deactivated_user_token_rejected(self, client, registered, db):
        from app.models import User

        token = login(client).json()["access_token"]
        db.query(User).one().is_active = False
        db.commit()
        assert client.get("/api/auth/me", headers=auth_header(token)).status_code == 401
