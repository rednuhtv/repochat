from typing import Literal, TypedDict

from app.graph.memory import Turn
from app.models.domain import RetrievedChunk


class Citation(TypedDict):
    file_path: str
    start_line: int
    end_line: int
    symbol_name: str | None
    code: str


class ChatState(TypedDict, total=False):
    repo_id: str
    collection_name: str
    question: str
    history: list[Turn]
    classification: Literal["code_question", "greeting_or_offtopic"]
    search_query: str
    candidates: list[RetrievedChunk]
    reranked: list[RetrievedChunk]
    relevance: Literal["relevant", "weak"]
    requeried: bool
    answer: str
    citations: list[Citation]
