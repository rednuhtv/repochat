from app.graph.state import ChatState
from app.llm.factory import get_llm_provider

_SYSTEM_PROMPT = (
    "You classify messages sent to a codebase chat assistant. "
    "Respond with exactly one word: 'code' if the message asks about the codebase "
    "(how something works, where something is implemented, explain a file/function, etc.), "
    "or 'chitchat' for greetings, thanks, or anything unrelated to the code."
)


async def classify_question(state: ChatState) -> dict:
    llm = get_llm_provider()
    label = (await llm.complete(_SYSTEM_PROMPT, state["question"])).strip().lower()
    classification = "greeting_or_offtopic" if "chitchat" in label else "code_question"
    return {"classification": classification}
