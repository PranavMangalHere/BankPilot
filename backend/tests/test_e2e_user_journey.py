"""
End-to-end tests following the complete user journey from USER-FLOW-PHASE-MAPPING.md.

Aisha's journey: Landing -> Signup -> Login -> Profile creation -> Photo upload
              -> Dashboard -> Loan recommendations -> Submit application -> Track status
"""
import json

import pytest

from app.agents.loan_graph import build_loan_graph, get_loan_agent
from app.main import app
from app.models import Profile
from app.seed_data import seed_loan_products
from app.utils.llm import LLMError
from tests.test_file_storage import JPG, PNG
from tests.test_loan_agent_nodes import fake_llm


AISHA = {
    "email": "aisha@example.com",
    "phone": "+919876543210",
    "password": "AishaSecure123",
}

AISHA_PROFILE = {
    "first_name": "Aisha",
    "last_name": "Khan",
    "date_of_birth": "1997-03-15",
    "gender": "Female",
    "occupation": "Marketing Manager",
    "annual_income": "720000",
    "employment_type": "Salaried",
}


def ids_reply(*ids):
    return json.dumps([{"product_id": i, "reasoning": f"Best match for id {i}"} for i in ids])


def use_fake_llm(reply):
    app.dependency_overrides[get_loan_agent] = lambda: build_loan_graph(fake_llm(reply))


@pytest.fixture(autouse=True)
def products(db):
    seed_loan_products(db)


@pytest.fixture
def photo_storage(tmp_path, storage):
    return storage


class TestFullUserJourney:
    """
    Follows Aisha's complete journey as described in USER-FLOW-PHASE-MAPPING.md:
    Phase 1: Landing & Account Setup (Steps 1-3)
    Phase 2: Profile Creation (Steps 4-7)
    Phase 3: Loan Application (Steps 8-12)
    """

    def test_complete_journey_signup_to_loan_application(self, client, db, photo_storage):
        # ============================================================
        # PHASE 1 - STEP 2: SIGNUP
        # User fills signup form with email, phone, password
        # ============================================================
        r = client.post("/api/auth/signup", json=AISHA)
        assert r.status_code == 201
        user = r.json()
        assert user["email"] == "aisha@example.com"
        assert user["user_type"] == "customer"
        assert user["is_active"] is True
        assert "password" not in user

        # ============================================================
        # PHASE 1 - STEP 2 (cont): LOGIN
        # After signup (and hypothetical verification), user logs in
        # ============================================================
        r = client.post(
            "/api/auth/login",
            json={"email": AISHA["email"], "password": AISHA["password"]},
        )
        assert r.status_code == 200
        token = r.json()["access_token"]
        assert r.json()["token_type"] == "bearer"
        headers = {"Authorization": f"Bearer {token}"}

        # Verify identity via /auth/me
        r = client.get("/api/auth/me", headers=headers)
        assert r.status_code == 200
        assert r.json()["email"] == "aisha@example.com"

        # ============================================================
        # PHASE 2 - STEP 4-6: PROFILE CREATION (personal + employment)
        # Multi-step form: personal info, employment details
        # ============================================================
        r = client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers)
        assert r.status_code == 201
        profile = r.json()
        profile_id = profile["profile_id"]
        assert profile["first_name"] == "Aisha"
        assert profile["last_name"] == "Khan"
        assert profile["occupation"] == "Marketing Manager"
        assert profile["annual_income"] == "720000.00"
        assert profile["employment_type"] == "Salaried"
        assert profile["date_of_birth"] == "1997-03-15"
        assert profile["gender"] == "Female"
        assert profile["profile_status"] == "incomplete"

        # ============================================================
        # PHASE 2 - STEP 5: PHOTO UPLOAD
        # User uploads profile photo
        # ============================================================
        r = client.post(
            "/api/upload/photo",
            files={"file": ("aisha_photo.png", PNG, "image/png")},
            headers=headers,
        )
        assert r.status_code == 200
        photo_path = r.json()["profile_photo_url"]
        assert photo_path.startswith("photos/")

        # Verify photo is linked to profile
        r = client.get("/api/profiles/me", headers=headers)
        assert r.json()["profile_photo_url"] == photo_path

        # ============================================================
        # PHASE 2 - STEP 7: REVIEW PROFILE (via /profiles/me)
        # User reviews their complete profile
        # ============================================================
        r = client.get(f"/api/profiles/{profile_id}", headers=headers)
        assert r.status_code == 200
        full_profile = r.json()
        assert full_profile["first_name"] == "Aisha"
        assert full_profile["profile_photo_url"] == photo_path
        assert full_profile["occupation"] == "Marketing Manager"

        # ============================================================
        # PHASE 3 - STEP 8: DASHBOARD
        # Aisha lands on dashboard, sees her profile and empty applications
        # ============================================================

        # Fetch profile for dashboard card
        r = client.get("/api/profiles/me", headers=headers)
        assert r.status_code == 200
        assert r.json()["first_name"] == "Aisha"

        # Fetch applications (empty at this point)
        r = client.get("/api/loans/applications", headers=headers)
        assert r.status_code == 200
        assert r.json()["applications"] == []

        # View available products (dashboard context)
        r = client.get("/api/products")
        assert r.status_code == 200
        products = r.json()
        assert products["count"] == 3

        # ============================================================
        # PHASE 3 - STEP 9-10: LOAN RECOMMENDATION (AI Processing)
        # Aisha describes her loan need; AI processes via LangGraph
        # ============================================================

        # Set credit score for realistic recommendation (normally from external service)
        db_profile = db.query(Profile).filter_by(profile_id=profile_id).one()
        db_profile.credit_score = 735
        db.commit()

        # Mock LLM to return personal loan (1) and auto loan (3) as recommendations
        use_fake_llm(ids_reply(1, 3))

        r = client.post(
            "/api/loans/recommend",
            json={
                "loan_need": "I need funds for buying a bike and renovating my kitchen. The bike costs 1.5L and kitchen work is 3L.",
                "loan_amount": 450000,
            },
            headers=headers,
        )
        assert r.status_code == 200
        recs = r.json()
        assert len(recs["recommendations"]) == 2
        assert len(recs["reasoning"]) > 0

        # ============================================================
        # PHASE 3 - STEP 11: VIEW RECOMMENDATIONS
        # Aisha sees ranked loan products
        # ============================================================
        rec_1 = recs["recommendations"][0]
        assert rec_1["product_name"] in ("BankPilot Personal Loan", "BankPilot Auto Loan")
        assert rec_1["eligibility_score"] > 0
        assert rec_1["reasoning"]
        assert "interest_rate_range" in rec_1
        assert "loan_type" in rec_1

        # ============================================================
        # PHASE 3 - STEP 12: SUBMIT APPLICATION
        # Aisha selects personal loan and submits application
        # ============================================================
        personal_loan_rec = next(
            r for r in recs["recommendations"] if r["product_name"] == "BankPilot Personal Loan"
        )

        r = client.post(
            "/api/loans/apply",
            json={
                "product_id": personal_loan_rec["product_id"],
                "loan_amount": 450000,
                "tenure_months": 36,
                "loan_purpose": "Bike purchase and kitchen renovation",
            },
            headers=headers,
        )
        assert r.status_code == 201
        application = r.json()
        assert application["application_code"].startswith("APP-")
        assert application["status"] == "submitted"
        assert application["product_name"] == "BankPilot Personal Loan"
        assert application["loan_amount_requested"] == "450000.00"
        assert application["tenure_months_requested"] == 36
        assert application["loan_purpose"] == "Bike purchase and kitchen renovation"
        assert application["submitted_date"] is not None

        # ============================================================
        # POST-SUBMISSION: Dashboard shows application
        # ============================================================
        r = client.get("/api/loans/applications", headers=headers)
        assert r.status_code == 200
        apps = r.json()["applications"]
        assert len(apps) == 1
        assert apps[0]["application_code"] == application["application_code"]
        assert apps[0]["status"] == "submitted"


class TestPhase1LandingAndAuth:
    """Phase 1: Landing & Account Setup (Steps 1-3)"""

    def test_signup_with_valid_credentials(self, client):
        r = client.post("/api/auth/signup", json=AISHA)
        assert r.status_code == 201
        assert r.json()["email"] == "aisha@example.com"
        assert r.json()["is_verified"] is False

    def test_signup_then_login_then_verify_identity(self, client):
        client.post("/api/auth/signup", json=AISHA)
        r = client.post(
            "/api/auth/login",
            json={"email": AISHA["email"], "password": AISHA["password"]},
        )
        token = r.json()["access_token"]
        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["email"] == "aisha@example.com"

    def test_duplicate_signup_blocked(self, client):
        client.post("/api/auth/signup", json=AISHA)
        r = client.post("/api/auth/signup", json=AISHA)
        assert r.status_code == 409

    def test_login_wrong_password_rejected(self, client):
        client.post("/api/auth/signup", json=AISHA)
        r = client.post(
            "/api/auth/login",
            json={"email": AISHA["email"], "password": "WrongPassword1"},
        )
        assert r.status_code == 401

    def test_protected_routes_require_auth(self, client):
        assert client.get("/api/profiles/me").status_code == 401
        assert client.get("/api/loans/applications").status_code == 401
        assert client.post("/api/profiles/create", json=AISHA_PROFILE).status_code == 401
        assert client.post("/api/loans/recommend", json={"loan_need": "test", "loan_amount": 100000}).status_code == 401


class TestPhase2ProfileCreation:
    """Phase 2: Profile Creation (Steps 4-7)"""

    def test_create_complete_profile(self, client, make_user):
        headers, _ = make_user()
        r = client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers)
        assert r.status_code == 201
        p = r.json()
        assert p["first_name"] == "Aisha"
        assert p["last_name"] == "Khan"
        assert p["date_of_birth"] == "1997-03-15"
        assert p["gender"] == "Female"
        assert p["occupation"] == "Marketing Manager"
        assert p["annual_income"] == "720000.00"
        assert p["employment_type"] == "Salaried"

    def test_annual_income_auto_persists(self, client, make_user):
        headers, _ = make_user()
        r = client.post(
            "/api/profiles/create",
            json={**AISHA_PROFILE, "annual_income": "720000"},
            headers=headers,
        )
        assert r.json()["annual_income"] == "720000.00"

    def test_profile_edit_preserves_other_fields(self, client, make_user):
        headers, _ = make_user()
        pid = client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers).json()["profile_id"]
        r = client.put(
            f"/api/profiles/{pid}",
            json={"occupation": "Senior Marketing Manager"},
            headers=headers,
        )
        assert r.status_code == 200
        assert r.json()["occupation"] == "Senior Marketing Manager"
        assert r.json()["first_name"] == "Aisha"
        assert r.json()["annual_income"] == "720000.00"

    def test_photo_upload_and_replacement(self, client, make_user, photo_storage):
        headers, _ = make_user()
        client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers)

        r1 = client.post(
            "/api/upload/photo",
            files={"file": ("photo1.png", PNG, "image/png")},
            headers=headers,
        )
        assert r1.status_code == 200
        path1 = r1.json()["profile_photo_url"]

        r2 = client.post(
            "/api/upload/photo",
            files={"file": ("photo2.jpg", JPG, "image/jpeg")},
            headers=headers,
        )
        assert r2.status_code == 200
        path2 = r2.json()["profile_photo_url"]
        assert path1 != path2

        me = client.get("/api/profiles/me", headers=headers)
        assert me.json()["profile_photo_url"] == path2

    def test_photo_requires_profile_first(self, client, make_user, photo_storage):
        headers, _ = make_user()
        r = client.post(
            "/api/upload/photo",
            files={"file": ("me.png", PNG, "image/png")},
            headers=headers,
        )
        assert r.status_code == 404

    def test_duplicate_profile_blocked(self, client, make_user):
        headers, _ = make_user()
        client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers)
        r = client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers)
        assert r.status_code == 409

    def test_profile_review_via_me_and_id(self, client, make_user):
        headers, _ = make_user()
        pid = client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers).json()["profile_id"]
        me = client.get("/api/profiles/me", headers=headers).json()
        by_id = client.get(f"/api/profiles/{pid}", headers=headers).json()
        assert me["profile_id"] == by_id["profile_id"]
        assert me["first_name"] == by_id["first_name"] == "Aisha"


class TestPhase3DashboardAndProducts:
    """Phase 3: Dashboard landing and product browsing (Step 8)"""

    def test_dashboard_data_with_profile(self, client, make_user):
        headers, _ = make_user()
        client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers)

        profile = client.get("/api/profiles/me", headers=headers).json()
        assert profile["first_name"] == "Aisha"

        apps = client.get("/api/loans/applications", headers=headers).json()
        assert apps["applications"] == []

    def test_dashboard_data_without_profile(self, client, make_user):
        headers, _ = make_user()
        r = client.get("/api/profiles/me", headers=headers)
        assert r.status_code == 404

        apps = client.get("/api/loans/applications", headers=headers).json()
        assert apps["applications"] == []

    def test_product_catalog_available(self, client):
        r = client.get("/api/products")
        assert r.status_code == 200
        products = r.json()
        assert products["count"] == 3
        names = [p["product_name"] for p in products["products"]]
        assert "BankPilot Personal Loan" in names
        assert "BankPilot Home Loan" in names
        assert "BankPilot Auto Loan" in names

    def test_product_detail_by_id(self, client):
        r = client.get("/api/products/1")
        assert r.status_code == 200
        p = r.json()
        assert p["product_name"] == "BankPilot Personal Loan"
        assert p["loan_type"] == "personal"

    def test_products_filter_by_type(self, client):
        r = client.get("/api/products?loan_type=personal")
        assert r.status_code == 200
        products = r.json()["products"]
        assert all(p["loan_type"] == "personal" for p in products)


class TestPhase3LoanRecommendations:
    """Phase 3: Loan Application with AI (Steps 9-11)"""

    def _make_aisha(self, client, make_user, db, credit_score=735):
        headers, _ = make_user()
        client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers)
        if credit_score is not None:
            profile = db.query(Profile).order_by(Profile.profile_id.desc()).first()
            profile.credit_score = credit_score
            db.commit()
        return headers

    def test_recommendation_with_good_profile(self, client, make_user, db):
        headers = self._make_aisha(client, make_user, db)
        use_fake_llm(ids_reply(1, 3))

        r = client.post(
            "/api/loans/recommend",
            json={
                "loan_need": "bike purchase and kitchen renovation",
                "loan_amount": 450000,
            },
            headers=headers,
        )
        assert r.status_code == 200
        data = r.json()
        assert len(data["recommendations"]) >= 1
        assert all(r["reasoning"] for r in data["recommendations"])
        assert all(r["eligibility_score"] > 0 for r in data["recommendations"])

    def test_recommendation_without_credit_score(self, client, make_user, db):
        headers = self._make_aisha(client, make_user, db, credit_score=None)
        use_fake_llm(ids_reply(1))

        r = client.post(
            "/api/loans/recommend",
            json={"loan_need": "bike purchase", "loan_amount": 200000},
            headers=headers,
        )
        assert r.status_code == 200
        recs = r.json()["recommendations"]
        assert all(r["credit_score_unverified"] is True for r in recs)

    def test_recommendation_requires_profile(self, client, make_user):
        headers, _ = make_user()
        r = client.post(
            "/api/loans/recommend",
            json={"loan_need": "test", "loan_amount": 100000},
            headers=headers,
        )
        assert r.status_code == 404

    def test_llm_failure_falls_back_to_rule_based(self, client, make_user, db):
        headers = self._make_aisha(client, make_user, db)
        app.dependency_overrides[get_loan_agent] = lambda: build_loan_graph(
            fake_llm(error=LLMError("service down"))
        )

        r = client.post(
            "/api/loans/recommend",
            json={"loan_need": "bike purchase", "loan_amount": 200000},
            headers=headers,
        )
        assert r.status_code == 200
        data = r.json()
        assert len(data["recommendations"]) >= 1
        assert "rule-based" in data["reasoning"][-1]

    def test_recommendation_response_shape(self, client, make_user, db):
        headers = self._make_aisha(client, make_user, db)
        use_fake_llm(ids_reply(1, 3))

        r = client.post(
            "/api/loans/recommend",
            json={"loan_need": "home renovation", "loan_amount": 300000},
            headers=headers,
        )
        data = r.json()
        for rec in data["recommendations"]:
            assert "product_id" in rec
            assert "product_name" in rec
            assert "loan_type" in rec
            assert "interest_rate_range" in rec
            assert isinstance(rec["interest_rate_range"], list)
            assert len(rec["interest_rate_range"]) == 2
            assert "eligibility_score" in rec
            assert "credit_score_unverified" in rec
            assert "reasoning" in rec


class TestPhase3LoanApplication:
    """Phase 3: Loan Application Submission (Step 12)"""

    def _make_aisha(self, client, make_user, db):
        headers, _ = make_user()
        client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers)
        profile = db.query(Profile).order_by(Profile.profile_id.desc()).first()
        profile.credit_score = 735
        db.commit()
        return headers

    def test_submit_personal_loan_application(self, client, make_user, db):
        headers = self._make_aisha(client, make_user, db)
        r = client.post(
            "/api/loans/apply",
            json={
                "product_id": 1,
                "loan_amount": 450000,
                "tenure_months": 36,
                "loan_purpose": "Bike purchase and kitchen renovation",
            },
            headers=headers,
        )
        assert r.status_code == 201
        app_data = r.json()
        assert app_data["application_code"].startswith("APP-")
        assert app_data["status"] == "submitted"
        assert app_data["product_name"] == "BankPilot Personal Loan"
        assert app_data["loan_amount_requested"] == "450000.00"
        assert app_data["tenure_months_requested"] == 36
        assert app_data["loan_purpose"] == "Bike purchase and kitchen renovation"

    def test_submit_auto_loan_application(self, client, make_user, db):
        headers = self._make_aisha(client, make_user, db)
        r = client.post(
            "/api/loans/apply",
            json={
                "product_id": 3,
                "loan_amount": 150000,
                "tenure_months": 24,
                "loan_purpose": "Two-wheeler purchase",
            },
            headers=headers,
        )
        assert r.status_code == 201
        assert r.json()["product_name"] == "BankPilot Auto Loan"

    def test_amount_outside_product_range_rejected(self, client, make_user, db):
        headers = self._make_aisha(client, make_user, db)
        r = client.post(
            "/api/loans/apply",
            json={"product_id": 1, "loan_amount": 10, "tenure_months": 12},
            headers=headers,
        )
        assert r.status_code == 400

    def test_multiple_applications_tracked(self, client, make_user, db):
        headers = self._make_aisha(client, make_user, db)

        client.post(
            "/api/loans/apply",
            json={"product_id": 1, "loan_amount": 200000, "tenure_months": 24},
            headers=headers,
        )
        client.post(
            "/api/loans/apply",
            json={"product_id": 3, "loan_amount": 150000, "tenure_months": 12},
            headers=headers,
        )

        apps = client.get("/api/loans/applications", headers=headers).json()["applications"]
        assert len(apps) == 2
        codes = {a["application_code"] for a in apps}
        assert len(codes) == 2


class TestMultiUserIsolation:
    """Verify that users cannot see each other's data."""

    def test_users_cannot_see_each_others_profiles(self, client, make_user):
        a_headers, _ = make_user()
        b_headers, _ = make_user()
        a_pid = client.post("/api/profiles/create", json=AISHA_PROFILE, headers=a_headers).json()["profile_id"]
        client.post("/api/profiles/create", json={**AISHA_PROFILE, "first_name": "Bob"}, headers=b_headers)

        r = client.get(f"/api/profiles/{a_pid}", headers=b_headers)
        assert r.status_code == 404

    def test_users_cannot_see_each_others_applications(self, client, make_user, db):
        a_headers, _ = make_user()
        b_headers, _ = make_user()
        client.post("/api/profiles/create", json=AISHA_PROFILE, headers=a_headers)
        client.post("/api/profiles/create", json={**AISHA_PROFILE, "first_name": "Bob"}, headers=b_headers)

        client.post(
            "/api/loans/apply",
            json={"product_id": 1, "loan_amount": 200000, "tenure_months": 24},
            headers=a_headers,
        )

        b_apps = client.get("/api/loans/applications", headers=b_headers).json()["applications"]
        assert b_apps == []

    def test_users_cannot_update_each_others_profiles(self, client, make_user):
        a_headers, _ = make_user()
        b_headers, _ = make_user()
        a_pid = client.post("/api/profiles/create", json=AISHA_PROFILE, headers=a_headers).json()["profile_id"]

        r = client.put(
            f"/api/profiles/{a_pid}",
            json={"occupation": "Hacker"},
            headers=b_headers,
        )
        assert r.status_code == 404


class TestInputValidationAcrossJourney:
    """Validation rules at each step of the journey."""

    def test_signup_rejects_bad_email(self, client):
        assert client.post("/api/auth/signup", json={**AISHA, "email": "not-email"}).status_code == 422

    def test_signup_rejects_short_password(self, client):
        assert client.post("/api/auth/signup", json={**AISHA, "password": "short"}).status_code == 422

    def test_signup_rejects_bad_phone(self, client):
        assert client.post("/api/auth/signup", json={**AISHA, "phone": "abc"}).status_code == 422

    def test_profile_rejects_empty_name(self, client, make_user):
        headers, _ = make_user()
        r = client.post("/api/profiles/create", json={**AISHA_PROFILE, "first_name": ""}, headers=headers)
        assert r.status_code == 422

    def test_profile_rejects_negative_income(self, client, make_user):
        headers, _ = make_user()
        r = client.post("/api/profiles/create", json={**AISHA_PROFILE, "annual_income": "-1"}, headers=headers)
        assert r.status_code == 422

    def test_profile_rejects_bad_dob(self, client, make_user):
        headers, _ = make_user()
        r = client.post("/api/profiles/create", json={**AISHA_PROFILE, "date_of_birth": "nope"}, headers=headers)
        assert r.status_code == 422

    def test_credit_score_range_enforced(self, client, make_user):
        headers, _ = make_user()
        pid = client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers).json()["profile_id"]
        assert client.put(f"/api/profiles/{pid}", json={"credit_score": 299}, headers=headers).status_code == 422
        assert client.put(f"/api/profiles/{pid}", json={"credit_score": 901}, headers=headers).status_code == 422
        assert client.put(f"/api/profiles/{pid}", json={"credit_score": 735}, headers=headers).status_code == 200

    def test_loan_recommend_rejects_blank_need(self, client, make_user, db):
        headers, _ = make_user()
        client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers)
        r = client.post(
            "/api/loans/recommend",
            json={"loan_need": "   ", "loan_amount": 100000},
            headers=headers,
        )
        assert r.status_code == 422

    def test_loan_recommend_rejects_zero_amount(self, client, make_user, db):
        headers, _ = make_user()
        client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers)
        r = client.post(
            "/api/loans/recommend",
            json={"loan_need": "test", "loan_amount": 0},
            headers=headers,
        )
        assert r.status_code == 422

    def test_loan_apply_rejects_negative_tenure(self, client, make_user, db):
        headers, _ = make_user()
        client.post("/api/profiles/create", json=AISHA_PROFILE, headers=headers)
        r = client.post(
            "/api/loans/apply",
            json={"product_id": 1, "loan_amount": 200000, "tenure_months": -1},
            headers=headers,
        )
        assert r.status_code == 422
