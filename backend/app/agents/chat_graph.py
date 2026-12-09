"""LangGraph workflow for one turn of the chat assistant.

    guard -> (decide) -> ask | recommend | tool | say | refuse -> compose -> END

Conversation state is persisted by the route (DB), so a turn is stateless here and
a server restart loses nothing. LLM, recommender and tool runner are injectable.
"""
from collections.abc import Callable

from langgraph.graph import END, StateGraph

from app.agents.chat_nodes import (
    ChatState,
    ask_node,
    compose_reply,
    guard,
    make_decide,
    make_recommend_node,
    make_tool_node,
    refuse_node,
    route,
    say_node,
)
from app.agents.chat_tools import ToolRunner
from app.utils.llm import call_llm


def build_chat_graph(
    recommender: Callable[[dict], dict],
    tool_runner: ToolRunner,
    llm_call: Callable[..., str] = call_llm,
):
    wf = StateGraph(ChatState)
    wf.add_node("guard", guard)
    wf.add_node("decide", make_decide(llm_call))
    wf.add_node("ask", ask_node)
    wf.add_node("recommend", make_recommend_node(recommender))
    wf.add_node("tool", make_tool_node(tool_runner))
    wf.add_node("say", say_node)
    wf.add_node("refuse", refuse_node)
    wf.add_node("compose", compose_reply)

    wf.set_entry_point("guard")
    # A guard hit already carries a decision, so the LLM is skipped entirely.
    wf.add_conditional_edges(
        "guard", lambda s: "refuse" if s.get("decision") else "decide",
        {"refuse": "refuse", "decide": "decide"},
    )
    targets = {k: k for k in ("ask", "recommend", "tool", "say", "refuse")}
    wf.add_conditional_edges("decide", route, targets)
    for node in targets:
        wf.add_edge(node, "compose")
    wf.add_edge("compose", END)
    return wf.compile()
