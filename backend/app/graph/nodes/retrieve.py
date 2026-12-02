import asyncio

from app.graph.state import ChatState
from app.retrieval.hybrid import hybrid_search

FETCH_K = 30


async def retrieve_candidates(state: ChatState) -> dict:
    query = state.get("search_query") or state["question"]
    candidates = await asyncio.to_thread(hybrid_search, state["collection_name"], query, FETCH_K, FETCH_K)
    return {"candidates": candidates}
