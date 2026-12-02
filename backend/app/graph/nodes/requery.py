from app.graph.prompts import REQUERY_SYSTEM_PROMPT, build_requery_prompt
from app.graph.state import ChatState
from app.llm.factory import get_llm_provider


async def reformulate_query(state: ChatState) -> dict:
    llm = get_llm_provider()
    previous_query = state.get("search_query") or state["question"]
    user = build_requery_prompt(state["question"], previous_query)
    new_query = (await llm.complete(REQUERY_SYSTEM_PROMPT, user)).strip()
    return {"search_query": new_query or previous_query, "requeried": True}
