from app.graph.state import ChatState
from app.llm.factory import get_llm_provider

_SYSTEM_PROMPT = (
    "The previous search for this question returned weak results. Reformulate the search query "
    "using different wording, synonyms, or more specific or more general terms. "
    "Reply with ONLY the new search query, no explanation."
)


async def reformulate_query(state: ChatState) -> dict:
    llm = get_llm_provider()
    previous_query = state.get("search_query") or state["question"]
    user = f"Original question: {state['question']}\nPrevious search query: {previous_query}"
    new_query = (await llm.complete(_SYSTEM_PROMPT, user)).strip()
    return {"search_query": new_query or previous_query, "requeried": True}
