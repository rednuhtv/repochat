from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.core.config import get_settings
from app.models.domain import Chunk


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


@lru_cache
def get_vector_store() -> VectorStore:
    settings = get_settings()
    if settings.qdrant_mode == "server":
        client = QdrantClient(url=settings.qdrant_url)
    else:
        client = QdrantClient(path=settings.qdrant_local_path)
    return VectorStore(client)
