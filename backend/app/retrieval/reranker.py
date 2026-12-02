from dataclasses import replace
from functools import lru_cache

from sentence_transformers import CrossEncoder

from app.core.config import get_settings
from app.models.domain import RetrievedChunk


class Reranker:
    def __init__(self, model_name: str):
        self._model = CrossEncoder(model_name)

    def rerank(self, query: str, candidates: list[RetrievedChunk], top_k: int) -> list[RetrievedChunk]:
        if not candidates:
            return []
        pairs = [(query, c.code) for c in candidates]
        scores = self._model.predict(pairs)
        ranked = sorted(zip(candidates, scores, strict=True), key=lambda pair: pair[1], reverse=True)
        return [replace(chunk, score=float(score)) for chunk, score in ranked[:top_k]]


@lru_cache
def get_reranker() -> Reranker:
    return Reranker(get_settings().reranker_model)
