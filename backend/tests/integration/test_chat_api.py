import json

from fastapi.testclient import TestClient

from app.main import app
from app.models.domain import RetrievedChunk

client = TestClient(app)


class FakeVectorStore:
    def __init__(self, exists: bool):
        self._exists = exists

    def collection_exists(self, collection_name: str) -> bool:
        return self._exists


class FakeRetrievalGraph:
    def __init__(self, state: dict):
        self._state = state

    async def ainvoke(self, _initial_state: dict) -> dict:
        return self._state


class FakeLLM:
    def __init__(self, tokens: list[str]):
        self._tokens = tokens

    async def stream(self, _system: str, _user: str):
        for token in self._tokens:
            yield token


def _parse_sse_events(raw_text: str) -> list[tuple[str, dict]]:
    events = []
    for block in raw_text.strip().split("\n\n"):
        if not block.strip():
            continue
        lines = block.splitlines()
        event = next(line.removeprefix("event: ") for line in lines if line.startswith("event: "))
        data_line = next(line.removeprefix("data: ") for line in lines if line.startswith("data: "))
        events.append((event, json.loads(data_line)))
    return events


def test_chat_returns_404_for_uningested_repo(monkeypatch):
    monkeypatch.setattr("app.api.routes_chat.get_vector_store", lambda: FakeVectorStore(exists=False))
    response = client.post("/api/chat/doesnotexist", json={"message": "hi"})
    assert response.status_code == 404
    assert response.json()["error_code"] == "repo_not_ingested"


def test_chat_streams_tokens_and_citations(monkeypatch):
    monkeypatch.setattr("app.api.routes_chat.get_vector_store", lambda: FakeVectorStore(exists=True))
    monkeypatch.setattr(
        "app.api.routes_chat.get_retrieval_graph",
        lambda: FakeRetrievalGraph(
            {
                "classification": "code_question",
                "reranked": [
                    RetrievedChunk(
                        chunk_id="c1",
                        score=1.0,
                        file_path="app/auth.py",
                        language="python",
                        kind="function",
                        symbol_name="login",
                        start_line=1,
                        end_line=5,
                        code="def login(): ...",
                    )
                ],
            }
        ),
    )
    monkeypatch.setattr("app.api.routes_chat.get_llm_provider", lambda: FakeLLM(["Login ", "happens ", "in [1]."]))

    with client.stream("POST", "/api/chat/abc123", json={"message": "how does login work?"}) as response:
        assert response.status_code == 200
        raw = "".join(response.iter_text())

    events = _parse_sse_events(raw)
    event_names = [name for name, _ in events]
    assert event_names == ["status", "status", "token", "token", "token", "citations", "done"]

    token_texts = [data["text"] for name, data in events if name == "token"]
    assert "".join(token_texts) == "Login happens in [1]."

    citations_event = next(data for name, data in events if name == "citations")
    assert citations_event["citations"][0]["file_path"] == "app/auth.py"


def test_chat_offtopic_message_skips_citations(monkeypatch):
    monkeypatch.setattr("app.api.routes_chat.get_vector_store", lambda: FakeVectorStore(exists=True))
    monkeypatch.setattr(
        "app.api.routes_chat.get_retrieval_graph",
        lambda: FakeRetrievalGraph({"classification": "greeting_or_offtopic"}),
    )
    monkeypatch.setattr("app.api.routes_chat.get_llm_provider", lambda: FakeLLM(["Hi", " there!"]))

    with client.stream("POST", "/api/chat/abc123", json={"message": "hello"}) as response:
        raw = "".join(response.iter_text())

    events = _parse_sse_events(raw)
    citations_event = next(data for name, data in events if name == "citations")
    assert citations_event["citations"] == []


def test_chat_rate_limit_returns_429_after_threshold(monkeypatch):
    monkeypatch.setattr("app.api.routes_chat.get_vector_store", lambda: FakeVectorStore(exists=False))

    from app.core.config import get_settings

    limit = int(get_settings().rate_limit_chat.split("/")[0])
    for _ in range(limit):
        response = client.post("/api/chat/doesnotexist", json={"message": "hi"})
        assert response.status_code == 404

    response = client.post("/api/chat/doesnotexist", json={"message": "hi"})
    assert response.status_code == 429
    assert response.json()["error_code"] == "rate_limit_exceeded"


def test_history_endpoint_reflects_appended_turn(monkeypatch):
    monkeypatch.setattr("app.api.routes_chat.get_vector_store", lambda: FakeVectorStore(exists=True))
    monkeypatch.setattr(
        "app.api.routes_chat.get_retrieval_graph",
        lambda: FakeRetrievalGraph({"classification": "greeting_or_offtopic"}),
    )
    monkeypatch.setattr("app.api.routes_chat.get_llm_provider", lambda: FakeLLM(["Hi!"]))

    with client.stream(
        "POST", "/api/chat/histrepo", json={"message": "hello", "session_id": "s1"}
    ) as response:
        "".join(response.iter_text())

    history = client.get("/api/chat/histrepo/history", params={"session_id": "s1"})
    assert history.status_code == 200
    body = history.json()
    assert body["turns"] == [{"question": "hello", "answer": "Hi!"}]
