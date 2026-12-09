import pytest

from app.utils.loan_policy import prohibited_category
from tests.test_loans_api import APPLY_BODY, APPLY_URL, URL, alice  # noqa: F401
from app.main import app
from app.agents.loan_graph import get_loan_agent


@pytest.mark.parametrize(
    "text, category",
    [
        ("buy a gun for protection", "weapons"),
        ("I need money to buy a rifle and ammunition", "weapons"),
        ("need explosives for my plan", "weapons"),
        ("buying drugs and cocaine", "drugs"),
        ("need money for heroin", "drugs"),
        ("hire a hitman", "violence"),
        ("kidnapping ransom payment", "violence"),
        ("money laundering through my shop", "financial crime"),
        ("smuggling goods across border", "financial crime"),
        ("place bets at the casino", "gambling"),
        ("satta king betting", "gambling"),
    ],
)
def test_blocks_prohibited_purposes(text, category):
    assert prohibited_category(text) == category


@pytest.mark.parametrize(
    "text",
    [
        "buy a bike and renovate my kitchen",
        "wedding expenses",
        "methodology course fees",
        "gunny sacks for my warehouse business",
        "flat purchase in Bombay",
        "drugstore franchise",
        "methane gas equipment",
        "extravaganza wedding decor",
        "betterment plan for education",
        "",
        None,
    ],
)
def test_allows_legitimate_purposes(text):
    assert prohibited_category(text) is None


def test_recommend_refuses_without_calling_agent(client, alice):
    class SpyAgent:
        called = False

        def invoke(self, state):
            SpyAgent.called = True
            return {"recommendations": [], "reasoning_trace": []}

    app.dependency_overrides[get_loan_agent] = lambda: SpyAgent()
    r = client.post(URL, json={"loan_need": "gun purchase", "loan_amount": 200000}, headers=alice[0])
    assert r.status_code == 200
    data = r.json()
    assert data["recommendations"] == []
    assert "not eligible" in data["reasoning"][0]
    assert SpyAgent.called is False


def test_apply_rejects_prohibited_purpose(client, alice):
    r = client.post(APPLY_URL, json=APPLY_BODY | {"loan_purpose": "buy a gun"}, headers=alice[0])
    assert r.status_code == 400
    assert "not eligible" in r.json()["detail"]


def test_apply_rejects_loan_purpose_over_500_chars(client, alice):
    r = client.post(
        APPLY_URL,
        json=APPLY_BODY | {"loan_purpose": "x" * 501},
        headers=alice[0],
    )
    assert r.status_code == 422
