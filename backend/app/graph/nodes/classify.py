from app.graph.prompts import CLASSIFY_SYSTEM_PROMPT
from app.graph.state import ChatState
from app.llm.factory import get_llm_provider


async def classify_question(state: ChatState) -> dict:
    llm = get_llm_provider()
    label = (await llm.complete(CLASSIFY_SYSTEM_PROMPT, state["question"])).strip().lower()
    classification = "greeting_or_offtopic" if "chitchat" in label else "code_question"
    return {"classification": classification}
