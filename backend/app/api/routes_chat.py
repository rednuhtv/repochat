from collections.abc import AsyncIterator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.sse import format_sse
from app.core.config import get_settings
from app.core.errors import AppError, RepoNotIngestedError
from app.core.logging import get_logger
from app.core.rate_limit import limiter
from app.graph.memory import get_session_memory
from app.graph.prompts import CHITCHAT_SYSTEM_PROMPT, CODE_SYSTEM_PROMPT, build_code_prompt
from app.graph.workflow import get_retrieval_graph
from app.llm.base import LLMError
from app.llm.factory import get_llm_provider
from app.models.domain import RetrievedChunk
from app.models.schemas import ChatHistoryResponse, ChatRequest, HistoryTurnSchema
from app.retrieval.vector_store import get_vector_store

router = APIRouter(prefix="/api/chat", tags=["chat"])
logger = get_logger(__name__)


def _citations_payload(reranked: list[RetrievedChunk]) -> list[dict]:
    return [
        {
            "file_path": c.file_path,
            "start_line": c.start_line,
            "end_line": c.end_line,
            "symbol_name": c.symbol_name,
            "code": c.code,
        }
        for c in reranked
    ]


def _memory_key(session_id: str | None, repo_id: str) -> str | None:
    """Scopes session memory per-repo so switching repos under the same session_id can't leak context."""
    return f"{session_id}:{repo_id}" if session_id else None


async def _stream_chat_response(repo_id: str, collection_name: str, message: str, session_id: str | None) -> AsyncIterator[str]:
    memory = get_session_memory()
    memory_key = _memory_key(session_id, repo_id)
    history = memory.get_history(memory_key)

    yield format_sse("status", {"phase": "retrieving"})
    try:
        retrieval_graph = get_retrieval_graph()
        state = await retrieval_graph.ainvoke(
            {"repo_id": repo_id, "collection_name": collection_name, "question": message, "history": history}
        )

        yield format_sse("status", {"phase": "generating"})
        llm = get_llm_provider()

        if state.get("classification") == "greeting_or_offtopic":
            system, user, citations = CHITCHAT_SYSTEM_PROMPT, message, []
        else:
            reranked = state.get("reranked", [])
            system = CODE_SYSTEM_PROMPT
            user = build_code_prompt(message, reranked, history)
            citations = _citations_payload(reranked)
    except AppError as exc:
        logger.error("chat_stream_setup_error", repo_id=repo_id, error_code=exc.error_code, message=exc.message)
        yield format_sse("error", {"message": exc.message})
        return

    answer_parts: list[str] = []
    try:
        async for token in llm.stream(system, user):
            answer_parts.append(token)
            yield format_sse("token", {"text": token})
    except LLMError as exc:
        logger.error("chat_stream_llm_error", repo_id=repo_id, message=exc.message)
        yield format_sse("error", {"message": exc.message})
        return

    full_answer = "".join(answer_parts)
    memory.append(memory_key, message, full_answer)

    yield format_sse("citations", {"citations": citations})
    yield format_sse("done", {})


@router.post("/{repo_id}")
@limiter.limit(get_settings().rate_limit_chat)
async def chat(request: Request, repo_id: str, body: ChatRequest) -> StreamingResponse:
    collection_name = f"repo_{repo_id}"
    if not get_vector_store().collection_exists(collection_name):
        raise RepoNotIngestedError(f"Repo '{repo_id}' has not been ingested yet")

    return StreamingResponse(
        _stream_chat_response(repo_id, collection_name, body.message, body.session_id),
        media_type="text/event-stream",
    )


@router.get("/{repo_id}/history", response_model=ChatHistoryResponse)
async def get_history(repo_id: str, session_id: str) -> ChatHistoryResponse:
    turns = get_session_memory().get_history(_memory_key(session_id, repo_id))
    return ChatHistoryResponse(
        session_id=session_id,
        turns=[HistoryTurnSchema(question=t.question, answer=t.answer) for t in turns],
    )
