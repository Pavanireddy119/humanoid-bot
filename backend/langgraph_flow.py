from typing import Any, Dict, List, Optional, TypedDict

try:
    from langgraph.graph import END, StateGraph
except Exception:  # pragma: no cover - allows import before dependencies are installed
    END = "__end__"
    StateGraph = None

from backend.agents.behavior_agent import analyze_behavior_node
from backend.agents.conversation_agent import handle_conversation_node
from backend.agents.decision_agent import decide_popup_node
from backend.agents.intent_agent import detect_intent_node
from backend.agents.rag_agent import retrieve_rag_node
from backend.agents.recommendation_agent import recommend_product_node
from backend.agents.sentiment_agent import detect_sentiment_node


class AgentState(TypedDict, total=False):
    session_id: str
    page: str
    message: str
    language: str
    model: Optional[str]
    behavior: Dict[str, Any]
    behavior_summary: Dict[str, Any]
    conversation_history: List[Dict[str, str]]
    sentiment: Dict[str, Any]
    decision: Dict[str, Any]
    should_engage: bool
    engagement_message: Optional[str]
    intent: str
    rag_context: str
    rag_sources: List[str]
    rag_source_details: List[Dict[str, str]]
    recommendation: Dict[str, Any]
    response: str


def build_graph():
    if StateGraph is None:
        return None

    workflow = StateGraph(AgentState)
    workflow.add_node("behavior_agent", analyze_behavior_node)
    workflow.add_node("intent_agent", detect_intent_node)
    workflow.add_node("sentiment_agent", detect_sentiment_node)
    workflow.add_node("rag_retrieval_agent", retrieve_rag_node)
    workflow.add_node("recommendation_agent", recommend_product_node)
    workflow.add_node("decision_agent", decide_popup_node)
    workflow.add_node("conversation_agent", handle_conversation_node)

    workflow.set_entry_point("behavior_agent")
    workflow.add_edge("behavior_agent", "intent_agent")
    workflow.add_edge("intent_agent", "sentiment_agent")
    workflow.add_edge("sentiment_agent", "rag_retrieval_agent")
    workflow.add_edge("rag_retrieval_agent", "recommendation_agent")
    workflow.add_edge("recommendation_agent", "decision_agent")
    workflow.add_edge("decision_agent", "conversation_agent")
    workflow.add_edge("conversation_agent", END)
    return workflow.compile()


bot_graph = build_graph()


async def run_banking_graph(state: AgentState) -> AgentState:
    if bot_graph is not None:
        return await bot_graph.ainvoke(state)

    fallback_state = dict(state)
    for node in (
        analyze_behavior_node,
        detect_intent_node,
        detect_sentiment_node,
        retrieve_rag_node,
        recommend_product_node,
        decide_popup_node,
    ):
        fallback_state.update(node(fallback_state) or {})
    fallback_state.update(await handle_conversation_node(fallback_state))
    return fallback_state
