from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class FakeVectorStore:
    def __init__(self, exists: bool):
        self._exists = exists

    def collection_exists(self, collection_name: str) -> bool:
        return self._exists


class FakeGraph:
    async def ainvoke(self, state):
        return {
            "answer": f"Answer to: {state['question']}",
            "citations": [
                {
                    "file_path": "app/auth.py",
                    "start_line": 1,
                    "end_line": 5,
                    "symbol_name": "login",
                    "code": "def login(): ...",
                }
            ],
        }


def test_chat_returns_404_for_uningested_repo(monkeypatch):
    monkeypatch.setattr("app.api.routes_chat.get_vector_store", lambda: FakeVectorStore(exists=False))
    response = client.post("/api/chat/doesnotexist", json={"message": "hi"})
    assert response.status_code == 404
    assert response.json()["error_code"] == "repo_not_ingested"


def test_chat_returns_answer_and_citations(monkeypatch):
    monkeypatch.setattr("app.api.routes_chat.get_vector_store", lambda: FakeVectorStore(exists=True))
    monkeypatch.setattr("app.api.routes_chat.get_chat_graph", lambda: FakeGraph())

    response = client.post("/api/chat/abc123", json={"message": "how does login work?"})
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "Answer to: how does login work?"
    assert body["citations"][0]["file_path"] == "app/auth.py"
