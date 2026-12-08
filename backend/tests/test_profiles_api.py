import pytest

BODY = {
    "first_name": "Jane",
    "last_name": "Doe",
    "occupation": "Engineer",
    "annual_income": "1200000.50",
    "date_of_birth": "1990-05-17",
}


@pytest.fixture
def alice(make_user):
    return make_user()


def create(client, headers, **overrides):
    return client.post("/api/profiles/create", json=BODY | overrides, headers=headers)


class TestCreate:
    def test_creates_profile_owned_by_token_user(self, client, alice):
        headers, user_id = alice
        r = create(client, headers)
        assert r.status_code == 201
        data = r.json()
        assert data["user_id"] == user_id
        assert data["first_name"] == "Jane"
        assert data["profile_status"] == "incomplete"

    def test_requires_auth(self, client):
        assert client.post("/api/profiles/create", json=BODY).status_code == 401

    def test_client_cannot_choose_user_or_server_fields(self, client, alice, make_user):
        headers, user_id = alice
        _, other_id = make_user()
        r = create(
            client, headers, user_id=other_id, profile_status="active"
        )
        assert r.status_code == 201
        data = r.json()
        assert data["user_id"] == user_id
        assert data["profile_status"] == "incomplete"

    def test_second_profile_conflicts(self, client, alice):
        headers, _ = alice
        create(client, headers)
        assert create(client, headers).status_code == 409

    @pytest.mark.parametrize(
        "override",
        [{"first_name": ""}, {"annual_income": "-1"}, {"date_of_birth": "nope"}],
    )
    def test_validation(self, client, alice, override):
        assert create(client, alice[0], **override).status_code == 422

    def test_missing_required_name(self, client, alice):
        r = client.post("/api/profiles/create", json={"last_name": "Doe"}, headers=alice[0])
        assert r.status_code == 422


class TestRead:
    def test_get_own_by_id_and_me(self, client, alice):
        headers, _ = alice
        pid = create(client, headers).json()["profile_id"]
        assert client.get(f"/api/profiles/{pid}", headers=headers).json()["profile_id"] == pid
        assert client.get("/api/profiles/me", headers=headers).json()["profile_id"] == pid

    def test_me_without_profile_is_404(self, client, alice):
        assert client.get("/api/profiles/me", headers=alice[0]).status_code == 404

    def test_other_users_profile_is_404(self, client, alice, make_user):
        pid = create(client, alice[0]).json()["profile_id"]
        bob_headers, _ = make_user()
        assert client.get(f"/api/profiles/{pid}", headers=bob_headers).status_code == 404

    def test_unknown_id_and_no_auth(self, client, alice):
        assert client.get("/api/profiles/999", headers=alice[0]).status_code == 404
        assert client.get("/api/profiles/1").status_code == 401


class TestUpdate:
    def test_partial_update_keeps_other_fields(self, client, alice):
        headers, _ = alice
        pid = create(client, headers).json()["profile_id"]
        r = client.put(f"/api/profiles/{pid}", json={"occupation": "Doctor"}, headers=headers)
        assert r.status_code == 200
        assert r.json()["occupation"] == "Doctor"
        assert r.json()["first_name"] == "Jane"

    def test_cannot_update_server_fields(self, client, alice):
        headers, _ = alice
        pid = create(client, headers).json()["profile_id"]
        r = client.put(f"/api/profiles/{pid}", json={"profile_status": "active"}, headers=headers)
        assert r.json()["profile_status"] == "incomplete"

    def test_credit_score_can_be_set_and_is_range_checked(self, client, alice):
        headers, _ = alice
        r = create(client, headers, credit_score=735)
        assert r.status_code == 201
        assert r.json()["credit_score"] == 735
        pid = r.json()["profile_id"]
        for bad in (299, 901):
            r = client.put(f"/api/profiles/{pid}", json={"credit_score": bad}, headers=headers)
            assert r.status_code == 422

    def test_cannot_update_other_users_profile(self, client, alice, make_user):
        pid = create(client, alice[0]).json()["profile_id"]
        bob_headers, _ = make_user()
        r = client.put(f"/api/profiles/{pid}", json={"occupation": "x"}, headers=bob_headers)
        assert r.status_code == 404

    def test_null_name_rejected(self, client, alice):
        headers, _ = alice
        pid = create(client, headers).json()["profile_id"]
        r = client.put(f"/api/profiles/{pid}", json={"first_name": None}, headers=headers)
        assert r.status_code == 422
