"""LangGraph workflow wiring for the loan recommendation agent."""
from collections.abc import Callable
from functools import lru_cache

from langgraph.graph import END, StateGraph

from app.agents.loan_agent import (
    LoanAgentState,
    extract_customer_data,
    filter_products,
    make_generate_recommendations,
    score_eligibility,
)
from app.utils.llm import call_llm


def build_loan_graph(llm_call: Callable[..., str] = call_llm):
    """Compile extract -> filter -> score -> recommend. `llm_call` is injectable."""
    workflow = StateGraph(LoanAgentState)

    workflow.add_node("extract", extract_customer_data)
    workflow.add_node("filter", filter_products)
    workflow.add_node("score", score_eligibility)
    workflow.add_node("recommend", make_generate_recommendations(llm_call))

    workflow.set_entry_point("extract")
    workflow.add_edge("extract", "filter")
    workflow.add_edge("filter", "score")
    workflow.add_edge("score", "recommend")
    workflow.add_edge("recommend", END)

    return workflow.compile()


@lru_cache
def get_loan_agent():
    return build_loan_graph()
