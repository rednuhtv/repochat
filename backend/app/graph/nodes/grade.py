from app.graph.prompts import GRADE_SYSTEM_PROMPT, build_grade_prompt
from app.graph.state import ChatState
from app.llm.factory import get_llm_provider


async def grade_relevance(state: ChatState) -> dict:
    reranked = state.get("reranked", [])
    if not reranked:
        return {"relevance": "weak"}

    llm = get_llm_provider()
    user = build_grade_prompt(state["question"], reranked)
    verdict = (await llm.complete(GRADE_SYSTEM_PROMPT, user)).strip().lower()
    return {"relevance": "relevant" if "relevant" in verdict else "weak"}
