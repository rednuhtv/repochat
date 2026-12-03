from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.core.config import get_settings
from app.models.domain import Chunk, RetrievedChunk


def _to_retrieved_chunk(chunk_id: str, score: float, payload: dict) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        score=score,
        file_path=payload["file_path"],
        language=payload["language"],
        kind=payload["kind"],
        symbol_name=payload.get("symbol_name"),
        start_line=payload["start_line"],
        end_line=payload["end_line"],
        code=payload["code"],
    )


class VectorStore:
    def __init__(self, client: QdrantClient):
        self._client = client

    def collection_exists(self, collection_name: str) -> bool:
        return self._client.collection_exists(collection_name)

    def ensure_collection(self, collection_name: str, vector_size: int) -> None:
        if not self.collection_exists(collection_name):
            self._client.create_collection(
                collection_name=collection_name,
                vectors_config=qmodels.VectorParams(size=vector_size, distance=qmodels.Distance.COSINE),
            )

    def upsert_chunks(self, collection_name: str, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        points = [
            qmodels.PointStruct(
                id=chunk.chunk_id,
                vector=vector,
                payload={
                    "repo_id": chunk.repo_id,
                    "file_path": chunk.file_path,
                    "language": chunk.language,
                    "kind": chunk.kind,
                    "symbol_name": chunk.symbol_name,
                    "start_line": chunk.start_line,
                    "end_line": chunk.end_line,
                    "code": chunk.code,
                },
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        self._client.upsert(collection_name=collection_name, points=points)

    def count(self, collection_name: str) -> int:
        return self._client.count(collection_name=collection_name, exact=True).count

    def delete_collection(self, collection_name: str) -> None:
        if self.collection_exists(collection_name):
            self._client.delete_collection(collection_name)

    def search(self, collection_name: str, query_vector: list[float], top_k: int) -> list[RetrievedChunk]:
        response = self._client.query_points(
            collection_name=collection_name, query=query_vector, limit=top_k, with_payload=True
        )
        return [_to_retrieved_chunk(str(p.id), p.score, p.payload) for p in response.points]

    def scroll_all(self, collection_name: str, batch_size: int = 256) -> list[RetrievedChunk]:
        results: list[RetrievedChunk] = []
        offset = None
        while True:
            records, offset = self._client.scroll(
                collection_name=collection_name, limit=batch_size, offset=offset, with_payload=True
            )
            results.extend(_to_retrieved_chunk(str(r.id), 0.0, r.payload) for r in records)
            if offset is None:
                break
        return results


@lru_cache
def get_vector_store() -> VectorStore:
    settings = get_settings()
    if settings.qdrant_mode == "server":
        client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
    else:
        client = QdrantClient(path=settings.qdrant_local_path)
    return VectorStore(client)
