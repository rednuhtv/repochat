from app.models.domain import RetrievedChunk
from app.retrieval.keyword_search import BM25Index, tokenize


def _chunk(chunk_id: str, code: str) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        score=0.0,
        file_path=f"{chunk_id}.py",
        language="python",
        kind="function",
        symbol_name=chunk_id,
        start_line=1,
        end_line=1,
        code=code,
    )


def test_tokenize_splits_camel_case_and_lowercases():
    assert tokenize("getUserById") == ["get", "user", "by", "id"]


def test_tokenize_splits_snake_case_and_numbers():
    assert tokenize("parse_json_v2") == ["parse", "json", "v", "2"]


def test_bm25_ranks_exact_identifier_match_first():
    # BM25's IDF underflows to zero when a term appears in exactly half of a
    # tiny corpus, so this needs a few documents to produce a meaningful score.
    index = BM25Index(
        [
            _chunk("auth", "def authenticate_user(token): return verify(token)"),
            _chunk("render", "def render_template(name): return template(name)"),
            _chunk("parse", "def parse_config(path): return load(path)"),
            _chunk("log", "def log_event(event): print(event)"),
        ]
    )
    results = index.search("authenticate_user", top_k=2)
    assert results[0].chunk_id == "auth"


def test_bm25_returns_empty_for_no_matches():
    index = BM25Index([_chunk("auth", "def authenticate_user(token): return verify(token)")])
    results = index.search("completely unrelated banana", top_k=5)
    assert results == []


def test_bm25_index_with_no_chunks_returns_empty():
    index = BM25Index([])
    assert index.search("anything", top_k=5) == []
