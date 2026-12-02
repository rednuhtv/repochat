from app.graph.state import ChatState
from app.llm.factory import get_llm_provider

_SYSTEM_PROMPT = (
    "You rewrite a user's question into a concise search query for a code search engine. "
    "Expand abbreviations, resolve vague references, and include likely identifier or file names. "
    "Reply with ONLY the rewritten query, no explanation."
)


async def rewrite_query(state: ChatState) -> dict:
    llm = get_llm_provider()
    rewritten = (await llm.complete(_SYSTEM_PROMPT, state["question"])).strip()
    return {"search_query": rewritten or state["question"]}
