from functools import lru_cache

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.graph.nodes.cite import attach_citations
from app.graph.nodes.classify import classify_question
from app.graph.nodes.generate import generate_answer
from app.graph.nodes.grade import grade_relevance
from app.graph.nodes.rerank import rerank_candidates
from app.graph.nodes.requery import reformulate_query
from app.graph.nodes.retrieve import retrieve_candidates
from app.graph.nodes.rewrite import rewrite_query
from app.graph.state import ChatState


def _route_after_classify(state: ChatState) -> str:
    return "offtopic" if state["classification"] == "greeting_or_offtopic" else "code"


def _route_after_grade(state: ChatState) -> str:
    if state["relevance"] == "weak" and not state.get("requeried"):
        return "requery"
    return "generate"


def build_chat_graph() -> CompiledStateGraph:
    graph = StateGraph(ChatState)

    graph.add_node("classify", classify_question)
    graph.add_node("rewrite", rewrite_query)
    graph.add_node("retrieve", retrieve_candidates)
    graph.add_node("rerank", rerank_candidates)
    graph.add_node("grade", grade_relevance)
    graph.add_node("requery", reformulate_query)
    graph.add_node("generate", generate_answer)
    graph.add_node("cite", attach_citations)

    graph.add_edge(START, "classify")
    graph.add_conditional_edges("classify", _route_after_classify, {"offtopic": "generate", "code": "rewrite"})
    graph.add_edge("rewrite", "retrieve")
    graph.add_edge("retrieve", "rerank")
    graph.add_edge("rerank", "grade")
    graph.add_conditional_edges("grade", _route_after_grade, {"requery": "requery", "generate": "generate"})
    graph.add_edge("requery", "retrieve")
    graph.add_edge("generate", "cite")
    graph.add_edge("cite", END)

    return graph.compile()


def build_retrieval_graph() -> CompiledStateGraph:
    """Same routing as the full chat graph, but stops right before generation.

    Used by the streaming chat endpoint: retrieval/grading isn't token-streamed
    (there's nothing to stream), only the final answer is — so the API layer
    runs this graph to get the graded, reranked chunks, then streams the LLM's
    answer itself via `LLMProvider.stream()` using the same prompts the
    non-streaming `generate` node uses.
    """
    graph = StateGraph(ChatState)

    graph.add_node("classify", classify_question)
    graph.add_node("rewrite", rewrite_query)
    graph.add_node("retrieve", retrieve_candidates)
    graph.add_node("rerank", rerank_candidates)
    graph.add_node("grade", grade_relevance)
    graph.add_node("requery", reformulate_query)

    graph.add_edge(START, "classify")
    graph.add_conditional_edges("classify", _route_after_classify, {"offtopic": END, "code": "rewrite"})
    graph.add_edge("rewrite", "retrieve")
    graph.add_edge("retrieve", "rerank")
    graph.add_edge("rerank", "grade")
    graph.add_conditional_edges("grade", _route_after_grade, {"requery": "requery", "generate": END})
    graph.add_edge("requery", "retrieve")

    return graph.compile()


@lru_cache
def get_chat_graph() -> CompiledStateGraph:
    return build_chat_graph()


@lru_cache
def get_retrieval_graph() -> CompiledStateGraph:
    return build_retrieval_graph()
