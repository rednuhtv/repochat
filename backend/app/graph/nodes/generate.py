from app.graph.state import ChatState
from app.llm.factory import get_llm_provider

_CHITCHAT_SYSTEM_PROMPT = (
    "You are RepoChat, an assistant that answers questions about a specific GitHub codebase. "
    "The user's message is a greeting or unrelated to the code. Respond briefly and naturally, "
    "and invite them to ask a question about the repository."
)

_CODE_SYSTEM_PROMPT = (
    "You are RepoChat, an expert assistant answering questions about a specific codebase using ONLY "
    "the provided code snippets. Cite sources inline using the snippet numbers in brackets, e.g. [1]. "
    "If the snippets don't contain enough information to answer, say so plainly instead of guessing."
)


async def generate_answer(state: ChatState) -> dict:
    llm = get_llm_provider()

    if state.get("classification") == "greeting_or_offtopic":
        answer = await llm.complete(_CHITCHAT_SYSTEM_PROMPT, state["question"])
        return {"answer": answer, "citations": []}

    reranked = state.get("reranked", [])
    context = "\n\n".join(
        f"[{i + 1}] {c.file_path} (lines {c.start_line}-{c.end_line}):\n{c.code}"
        for i, c in enumerate(reranked)
    )
    user = f"Question: {state['question']}\n\nRelevant code snippets:\n{context}"
    answer = await llm.complete(_CODE_SYSTEM_PROMPT, user)
    return {"answer": answer}
