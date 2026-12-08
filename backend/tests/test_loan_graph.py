import json

from app.agents.loan_graph import build_loan_graph, get_loan_agent
from app.utils.llm import LLMError
from tests.test_loan_agent_nodes import fake_llm, make_state, product

NODE_ORDER = [
    "Extracted profile",
    "Filtered by",
    "Calculated eligibility",
    "AI selected",
]


def test_graph_compiles_with_expected_nodes():
    nodes = set(build_loan_graph(fake_llm("[]")).get_graph().nodes)
    assert {"extract", "filter", "score", "recommend"} <= nodes


def test_default_agent_is_cached_and_compiles_without_network():
    assert get_loan_agent() is get_loan_agent()


def test_end_to_end_runs_nodes_in_order_and_returns_recommendations():
    reply = json.dumps([{"product_id": 2, "reasoning": "Best rate."}])
    state = make_state([product(1), product(2), product(3, max_amount=1_000.0)])

    result = build_loan_graph(fake_llm(reply)).invoke(state)

    assert [r["product_id"] for r in result["recommendations"]] == [2]
    assert {p["product_id"] for p in result["filtered_products"]} == {1, 2}
    trace = result["reasoning_trace"]
    assert len(trace) == len(NODE_ORDER)
    for entry, expected in zip(trace, NODE_ORDER):
        assert expected in entry


def test_end_to_end_falls_back_when_llm_down():
    result = build_loan_graph(fake_llm(error=LLMError("down"))).invoke(
        make_state([product(1), product(2)])
    )
    assert len(result["recommendations"]) == 2
    assert "rule-based" in result["reasoning_trace"][-1]


def test_end_to_end_with_no_eligible_products():
    result = build_loan_graph(fake_llm("[]")).invoke(make_state([product(1)], amount=1.0))
    assert result["recommendations"] == []
    assert len(result["reasoning_trace"]) == 4
