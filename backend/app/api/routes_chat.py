from fastapi import APIRouter

from app.core.errors import RepoNotIngestedError
from app.graph.workflow import get_chat_graph
from app.models.schemas import ChatRequest, ChatResponse, CitationSchema
from app.retrieval.vector_store import get_vector_store

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/{repo_id}", response_model=ChatResponse)
async def chat(repo_id: str, body: ChatRequest) -> ChatResponse:
    collection_name = f"repo_{repo_id}"
    if not get_vector_store().collection_exists(collection_name):
        raise RepoNotIngestedError(f"Repo '{repo_id}' has not been ingested yet")

    graph = get_chat_graph()
    result = await graph.ainvoke(
        {"repo_id": repo_id, "collection_name": collection_name, "question": body.message}
    )
    return ChatResponse(
        answer=result["answer"],
        citations=[CitationSchema(**citation) for citation in result["citations"]],
    )
