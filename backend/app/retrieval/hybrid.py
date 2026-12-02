from dataclasses import replace

from app.models.domain import RetrievedChunk
from app.retrieval.embeddings import get_embedding_provider
from app.retrieval.keyword_search import get_bm25_index
from app.retrieval.vector_store import get_vector_store

_RRF_K = 60


def hybrid_search(collection_name: str, query: str, top_k: int = 20, fetch_k: int = 30) -> list[RetrievedChunk]:
    """Combines dense vector search with BM25 keyword search via reciprocal rank fusion.

    Code retrieval benefits from exact-identifier matches (BM25) that
    embeddings alone often miss, on top of the semantic recall vectors give.
    """
    embedder = get_embedding_provider()
    query_vector = embedder.embed([query])[0]

    vector_hits = get_vector_store().search(collection_name, query_vector, top_k=fetch_k)
    keyword_hits = get_bm25_index(collection_name).search(query, top_k=fetch_k)

    fused_scores: dict[str, float] = {}
    chunk_by_id: dict[str, RetrievedChunk] = {}

    for rank, chunk in enumerate(vector_hits):
        fused_scores[chunk.chunk_id] = fused_scores.get(chunk.chunk_id, 0.0) + 1.0 / (_RRF_K + rank + 1)
        chunk_by_id[chunk.chunk_id] = chunk

    for rank, chunk in enumerate(keyword_hits):
        fused_scores[chunk.chunk_id] = fused_scores.get(chunk.chunk_id, 0.0) + 1.0 / (_RRF_K + rank + 1)
        chunk_by_id.setdefault(chunk.chunk_id, chunk)

    ranked_ids = sorted(fused_scores, key=lambda cid: fused_scores[cid], reverse=True)
    return [replace(chunk_by_id[cid], score=fused_scores[cid]) for cid in ranked_ids[:top_k]]
