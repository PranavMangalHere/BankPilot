import json

import pytest

from app.agents.loan_graph import build_loan_graph, get_loan_agent
from app.main import app
from app.models import Profile
from app.seed_data import seed_loan_products
from app.utils.llm import LLMError
from tests.test_loan_agent_nodes import fake_llm

URL = "/api/loans/recommend"
BODY = {"loan_need": "wedding expenses", "loan_amount": 200000}


@pytest.fixture(autouse=True)
def products(db):
    seed_loan_products(db)


def make_profile(client, headers, db, income="2000000", credit_score=750):
    client.post(
        "/api/profiles/create",
        json={"first_name": "Jane", "last_name": "Doe", "annual_income": income},
        headers=headers,
    )
    if credit_score is not None:  # server-controlled field, so set it directly
        profile = db.query(Profile).order_by(Profile.profile_id.desc()).first()
        profile.credit_score = credit_score
        db.commit()


def use_llm(llm):
    app.dependency_overrides[get_loan_agent] = lambda: build_loan_graph(llm)


@pytest.fixture
def alice(make_user, client, db):
    headers, user_id = make_user()
    make_profile(client, headers, db)
    return headers, user_id


def ids_reply(*ids):
    return json.dumps([{"product_id": i, "reasoning": f"reason {i}"} for i in ids])


class TestAuthAndProfile:
    def test_requires_auth(self, client):
        assert client.post(URL, json=BODY).status_code == 401

    def test_user_without_profile_gets_404(self, client, make_user):
        headers, _ = make_user()
        r = client.post(URL, json=BODY, headers=headers)
        assert r.status_code == 404
        assert "profile" in r.json()["detail"].lower()


class TestValidation:
    @pytest.mark.parametrize(
        "override",
        [
            {"loan_need": ""},
            {"loan_need": "   "},
            {"loan_need": "x" * 501},
            {"loan_amount": 0},
            {"loan_amount": -5},
            {"loan_amount": 10**10},
            {"loan_amount": "abc"},
        ],
    )
    def test_rejects_bad_input(self, client, alice, override):
        assert client.post(URL, json=BODY | override, headers=alice[0]).status_code == 422

    def test_missing_fields(self, client, alice):
        assert client.post(URL, json={}, headers=alice[0]).status_code == 422


class TestRecommend:
    def test_returns_recommendations_with_reasoning_and_trace(self, client, alice):
        # Home loan (id 2) has a 10 lakh minimum, so it is filtered out for 2 lakh;
        # the model naming it anyway must not get it through.
        use_llm(fake_llm(ids_reply(1, 2, 3)))
        r = client.post(URL, json=BODY, headers=alice[0])
        assert r.status_code == 200
        data = r.json()
        assert [x["product_id"] for x in data["recommendations"]] == [1, 3]
        assert all(x["reasoning"] for x in data["recommendations"])
        assert len(data["reasoning"]) == 4
        assert data["recommendations"][0].keys() == {
            "product_id", "product_name", "loan_type", "interest_rate_range",
            "eligibility_score", "credit_score_unverified", "reasoning",
        }

    def test_agent_input_comes_from_token_user_not_request(self, client, make_user, db):
        a_headers, a_id = make_user()
        make_profile(client, a_headers, db, income="2000000", credit_score=750)
        b_headers, b_id = make_user()
        make_profile(client, b_headers, db, income="100", credit_score=300)

        seen = {}

        class SpyAgent:
            def invoke(self, state):
                seen.update(state)
                return {"recommendations": [], "reasoning_trace": ["spy"]}

        app.dependency_overrides[get_loan_agent] = lambda: SpyAgent()
        r = client.post(URL, json=BODY | {"user_id": b_id}, headers=a_headers)

        assert r.status_code == 200
        assert seen["user_id"] == a_id
        assert seen["profile_data"]["annual_income"] == 2_000_000.0
        assert seen["profile_data"]["credit_score"] == 750
        assert seen["loan_amount"] == 200000

    def test_missing_credit_score_is_flagged_not_invented(self, client, make_user, db):
        headers, _ = make_user()
        make_profile(client, headers, db, credit_score=None)
        use_llm(fake_llm(ids_reply(1)))
        data = client.post(URL, json=BODY, headers=headers).json()
        assert data["recommendations"][0]["credit_score_unverified"] is True

    def test_llm_failure_still_returns_rule_based_results(self, client, alice):
        use_llm(fake_llm(error=LLMError("down")))
        r = client.post(URL, json=BODY, headers=alice[0])
        assert r.status_code == 200
        data = r.json()
        assert data["recommendations"]
        assert "rule-based" in data["reasoning"][-1]

    def test_no_eligible_products_returns_empty_list(self, client, alice):
        use_llm(fake_llm("[]"))
        r = client.post(URL, json=BODY | {"loan_amount": 1}, headers=alice[0])
        assert r.status_code == 200
        assert r.json()["recommendations"] == []
