import re
from dataclasses import replace
from functools import lru_cache

from rank_bm25 import BM25Okapi

from app.models.domain import RetrievedChunk
from app.retrieval.vector_store import get_vector_store

_WORD_RE = re.compile(r"[A-Za-z]+|\d+")
_CAMEL_BOUNDARY_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def tokenize(text: str) -> list[str]:
    """Code-aware tokenizer: splits on non-alphanumerics and camelCase boundaries."""
    tokens: list[str] = []
    for raw in _WORD_RE.findall(text):
        tokens.extend(part.lower() for part in _CAMEL_BOUNDARY_RE.split(raw) if part)
    return tokens


class BM25Index:
    def __init__(self, chunks: list[RetrievedChunk]):
        self._chunks = chunks
        self._bm25 = BM25Okapi([tokenize(c.code) for c in chunks]) if chunks else None

    def search(self, query: str, top_k: int) -> list[RetrievedChunk]:
        if self._bm25 is None:
            return []
        scores = self._bm25.get_scores(tokenize(query))
        ranked = sorted(zip(self._chunks, scores, strict=True), key=lambda pair: pair[1], reverse=True)
        return [
            replace(chunk, score=float(score))
            for chunk, score in ranked[:top_k]
            if score > 0
        ]


@lru_cache(maxsize=32)
def get_bm25_index(collection_name: str) -> BM25Index:
    chunks = get_vector_store().scroll_all(collection_name)
    return BM25Index(chunks)
