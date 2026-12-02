from app.graph.memory import Turn
from app.models.domain import RetrievedChunk

CLASSIFY_SYSTEM_PROMPT = (
    "You classify messages sent to a codebase chat assistant. "
    "Respond with exactly one word: 'code' if the message asks about the codebase "
    "(how something works, where something is implemented, explain a file/function, etc.), "
    "or 'chitchat' for greetings, thanks, or anything unrelated to the code."
)

REWRITE_SYSTEM_PROMPT = (
    "You rewrite a user's question into a concise search query for a code search engine. "
    "Use the conversation history to resolve pronouns or vague references (e.g. 'it', 'that function'). "
    "Expand abbreviations and include likely identifier or file names. "
    "Reply with ONLY the rewritten query, no explanation."
)

GRADE_SYSTEM_PROMPT = (
    "You judge whether the given code snippets contain enough information to answer the user's "
    "question. Respond with exactly one word: 'relevant' or 'weak'."
)

REQUERY_SYSTEM_PROMPT = (
    "The previous search for this question returned weak results. Reformulate the search query "
    "using different wording, synonyms, or more specific or more general terms. "
    "Reply with ONLY the new search query, no explanation."
)

CHITCHAT_SYSTEM_PROMPT = (
    "You are RepoChat, an assistant that answers questions about a specific GitHub codebase. "
    "The user's message is a greeting or unrelated to the code. Respond briefly and naturally, "
    "and invite them to ask a question about the repository."
)

CODE_SYSTEM_PROMPT = (
    "You are RepoChat, an expert assistant answering questions about a specific codebase using ONLY "
    "the provided code snippets. Cite sources inline using the snippet numbers in brackets, e.g. [1]. "
    "If the snippets don't contain enough information to answer, say so plainly instead of guessing."
)

_MAX_HISTORY_TURNS = 5
_GRADE_SNIPPET_PREVIEW_CHARS = 300
_GRADE_MAX_SNIPPETS = 4


def format_history(history: list[Turn]) -> str:
    if not history:
        return ""
    recent = history[-_MAX_HISTORY_TURNS:]
    return "\n\n".join(f"User: {t.question}\nAssistant: {t.answer}" for t in recent)


def build_rewrite_prompt(question: str, history: list[Turn]) -> str:
    history_block = format_history(history)
    if not history_block:
        return question
    return f"Conversation so far:\n{history_block}\n\nCurrent question: {question}"


def build_grade_prompt(question: str, reranked: list[RetrievedChunk]) -> str:
    snippets = "\n\n".join(
        f"{c.file_path} ({c.symbol_name or c.kind}):\n{c.code[:_GRADE_SNIPPET_PREVIEW_CHARS]}"
        for c in reranked[:_GRADE_MAX_SNIPPETS]
    )
    return f"Question: {question}\n\nSnippets:\n{snippets}"


def build_requery_prompt(question: str, previous_query: str) -> str:
    return f"Original question: {question}\nPrevious search query: {previous_query}"


def build_code_prompt(question: str, reranked: list[RetrievedChunk], history: list[Turn]) -> str:
    context = "\n\n".join(
        f"[{i + 1}] {c.file_path} (lines {c.start_line}-{c.end_line}):\n{c.code}"
        for i, c in enumerate(reranked)
    )
    history_block = format_history(history)
    history_prefix = f"Conversation so far:\n{history_block}\n\n" if history_block else ""
    return f"{history_prefix}Question: {question}\n\nRelevant code snippets:\n{context}"
