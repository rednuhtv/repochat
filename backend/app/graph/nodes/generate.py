from app.graph.prompts import CHITCHAT_SYSTEM_PROMPT, CODE_SYSTEM_PROMPT, build_code_prompt
from app.graph.state import ChatState
from app.llm.factory import get_llm_provider


async def generate_answer(state: ChatState) -> dict:
    llm = get_llm_provider()

    if state.get("classification") == "greeting_or_offtopic":
        answer = await llm.complete(CHITCHAT_SYSTEM_PROMPT, state["question"])
        return {"answer": answer, "citations": []}

    user = build_code_prompt(state["question"], state.get("reranked", []), state.get("history", []))
    answer = await llm.complete(CODE_SYSTEM_PROMPT, user)
    return {"answer": answer}
