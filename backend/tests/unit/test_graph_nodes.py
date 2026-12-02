import pytest

from app.graph.nodes.cite import attach_citations
from app.graph.nodes.classify import classify_question
from app.graph.nodes.generate import generate_answer
from app.graph.nodes.grade import grade_relevance
from app.graph.nodes.requery import reformulate_query
from app.graph.nodes.rewrite import rewrite_query
from app.models.domain import RetrievedChunk


class FakeLLM:
    def __init__(self, response: str):
        self.response = response
        self.calls: list[tuple[str, str]] = []

    async def complete(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        return self.response


def _chunk(**overrides) -> RetrievedChunk:
    defaults = dict(
        chunk_id="c1",
        score=1.0,
        file_path="app/auth.py",
        language="python",
        kind="function",
        symbol_name="login",
        start_line=10,
        end_line=20,
        code="def login(user):\n    return authenticate(user)",
    )
    return RetrievedChunk(**{**defaults, **overrides})


@pytest.mark.asyncio
async def test_classify_detects_code_question(monkeypatch):
    monkeypatch.setattr("app.graph.nodes.classify.get_llm_provider", lambda: FakeLLM("code"))
    result = await classify_question({"question": "Where is the login function?"})
    assert result["classification"] == "code_question"


@pytest.mark.asyncio
async def test_classify_detects_chitchat(monkeypatch):
    monkeypatch.setattr("app.graph.nodes.classify.get_llm_provider", lambda: FakeLLM("chitchat"))
    result = await classify_question({"question": "hi there!"})
    assert result["classification"] == "greeting_or_offtopic"


@pytest.mark.asyncio
async def test_rewrite_falls_back_to_question_on_empty_response(monkeypatch):
    monkeypatch.setattr("app.graph.nodes.rewrite.get_llm_provider", lambda: FakeLLM("   "))
    result = await rewrite_query({"question": "how does login work"})
    assert result["search_query"] == "how does login work"


@pytest.mark.asyncio
async def test_rewrite_uses_llm_output(monkeypatch):
    monkeypatch.setattr("app.graph.nodes.rewrite.get_llm_provider", lambda: FakeLLM("login authentication flow"))
    result = await rewrite_query({"question": "how does login work"})
    assert result["search_query"] == "login authentication flow"


@pytest.mark.asyncio
async def test_grade_relevant(monkeypatch):
    monkeypatch.setattr("app.graph.nodes.grade.get_llm_provider", lambda: FakeLLM("relevant"))
    result = await grade_relevance({"question": "q", "reranked": [_chunk()]})
    assert result["relevance"] == "relevant"


@pytest.mark.asyncio
async def test_grade_weak(monkeypatch):
    monkeypatch.setattr("app.graph.nodes.grade.get_llm_provider", lambda: FakeLLM("weak"))
    result = await grade_relevance({"question": "q", "reranked": [_chunk()]})
    assert result["relevance"] == "weak"


@pytest.mark.asyncio
async def test_grade_weak_when_no_candidates():
    result = await grade_relevance({"question": "q", "reranked": []})
    assert result["relevance"] == "weak"


@pytest.mark.asyncio
async def test_requery_marks_requeried_and_sets_new_query(monkeypatch):
    monkeypatch.setattr("app.graph.nodes.requery.get_llm_provider", lambda: FakeLLM("authentication middleware"))
    result = await reformulate_query({"question": "how does login work", "search_query": "login"})
    assert result["requeried"] is True
    assert result["search_query"] == "authentication middleware"


@pytest.mark.asyncio
async def test_generate_chitchat_path_has_no_citations(monkeypatch):
    monkeypatch.setattr("app.graph.nodes.generate.get_llm_provider", lambda: FakeLLM("Hi! Ask me about the repo."))
    result = await generate_answer({"question": "hello", "classification": "greeting_or_offtopic"})
    assert result["citations"] == []
    assert "Hi" in result["answer"]


@pytest.mark.asyncio
async def test_generate_code_path_includes_context_in_prompt(monkeypatch):
    fake = FakeLLM("Login happens in [1].")
    monkeypatch.setattr("app.graph.nodes.generate.get_llm_provider", lambda: fake)
    result = await generate_answer(
        {"question": "how does login work", "classification": "code_question", "reranked": [_chunk()]}
    )
    assert result["answer"] == "Login happens in [1]."
    _, user_prompt = fake.calls[0]
    assert "app/auth.py" in user_prompt
    assert "def login" in user_prompt


def test_cite_maps_reranked_chunks_to_citations():
    result = attach_citations({"classification": "code_question", "reranked": [_chunk()]})
    assert result["citations"] == [
        {
            "file_path": "app/auth.py",
            "start_line": 10,
            "end_line": 20,
            "symbol_name": "login",
            "code": "def login(user):\n    return authenticate(user)",
        }
    ]


def test_cite_returns_empty_for_offtopic():
    result = attach_citations({"classification": "greeting_or_offtopic", "reranked": [_chunk()]})
    assert result["citations"] == []
