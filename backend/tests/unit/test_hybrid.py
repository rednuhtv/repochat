from app.models.domain import RetrievedChunk
from app.retrieval import hybrid


def _chunk(chunk_id: str, score: float) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        score=score,
        file_path=f"{chunk_id}.py",
        language="python",
        kind="function",
        symbol_name=chunk_id,
        start_line=1,
        end_line=1,
        code="pass",
    )


class FakeEmbedder:
    def embed(self, texts, batch_size=32):
        return [[0.1, 0.2, 0.3] for _ in texts]


class FakeVectorStore:
    def __init__(self, hits):
        self._hits = hits

    def search(self, collection_name, query_vector, top_k):
        return self._hits[:top_k]


class FakeBM25Index:
    def __init__(self, hits):
        self._hits = hits

    def search(self, query, top_k):
        return self._hits[:top_k]


def test_hybrid_search_fuses_vector_and_keyword_results(monkeypatch):
    vector_hits = [_chunk("a", 0.9), _chunk("b", 0.8), _chunk("c", 0.5)]
    keyword_hits = [_chunk("b", 5.0), _chunk("d", 3.0)]

    monkeypatch.setattr(hybrid, "get_embedding_provider", lambda: FakeEmbedder())
    monkeypatch.setattr(hybrid, "get_vector_store", lambda: FakeVectorStore(vector_hits))
    monkeypatch.setattr(hybrid, "get_bm25_index", lambda collection_name: FakeBM25Index(keyword_hits))

    results = hybrid.hybrid_search("repo_x", "query", top_k=10, fetch_k=10)
    result_ids = [r.chunk_id for r in results]

    # "b" appears in both lists (high in each) so it should be ranked first after fusion.
    assert result_ids[0] == "b"
    assert set(result_ids) == {"a", "b", "c", "d"}


def test_hybrid_search_handles_no_keyword_hits(monkeypatch):
    vector_hits = [_chunk("a", 0.9)]

    monkeypatch.setattr(hybrid, "get_embedding_provider", lambda: FakeEmbedder())
    monkeypatch.setattr(hybrid, "get_vector_store", lambda: FakeVectorStore(vector_hits))
    monkeypatch.setattr(hybrid, "get_bm25_index", lambda collection_name: FakeBM25Index([]))

    results = hybrid.hybrid_search("repo_x", "query", top_k=10, fetch_k=10)
    assert [r.chunk_id for r in results] == ["a"]
