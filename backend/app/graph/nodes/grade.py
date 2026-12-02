from app.graph.state import ChatState
from app.llm.factory import get_llm_provider

_SYSTEM_PROMPT = (
    "You judge whether the given code snippets contain enough information to answer the user's "
    "question. Respond with exactly one word: 'relevant' or 'weak'."
)
_SNIPPET_PREVIEW_CHARS = 300
_MAX_SNIPPETS_FOR_GRADING = 4


async def grade_relevance(state: ChatState) -> dict:
    reranked = state.get("reranked", [])
    if not reranked:
        return {"relevance": "weak"}

    llm = get_llm_provider()
    snippets = "\n\n".join(
        f"{c.file_path} ({c.symbol_name or c.kind}):\n{c.code[:_SNIPPET_PREVIEW_CHARS]}"
        for c in reranked[:_MAX_SNIPPETS_FOR_GRADING]
    )
    user = f"Question: {state['question']}\n\nSnippets:\n{snippets}"
    verdict = (await llm.complete(_SYSTEM_PROMPT, user)).strip().lower()
    return {"relevance": "relevant" if "relevant" in verdict else "weak"}
