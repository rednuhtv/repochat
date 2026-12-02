import asyncio

from app.graph.state import ChatState
from app.retrieval.reranker import get_reranker

TOP_K = 6


async def rerank_candidates(state: ChatState) -> dict:
    reranker = get_reranker()
    query = state.get("search_query") or state["question"]
    reranked = await asyncio.to_thread(reranker.rerank, query, state.get("candidates", []), TOP_K)
    return {"reranked": reranked}
