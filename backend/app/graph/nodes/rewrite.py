from app.graph.prompts import REWRITE_SYSTEM_PROMPT, build_rewrite_prompt
from app.graph.state import ChatState
from app.llm.factory import get_llm_provider


async def rewrite_query(state: ChatState) -> dict:
    llm = get_llm_provider()
    user = build_rewrite_prompt(state["question"], state.get("history", []))
    rewritten = (await llm.complete(REWRITE_SYSTEM_PROMPT, user)).strip()
    return {"search_query": rewritten or state["question"]}
