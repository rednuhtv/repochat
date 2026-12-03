import json

from fastapi.testclient import TestClient

from app.core.errors import RepoTooLargeError
from app.main import app
from app.models.domain import IngestionProgress, RepoMeta, RepoOverview

client = TestClient(app)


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


def test_ingest_streams_progress_then_complete(monkeypatch):
    def fake_ingest_repo(url, progress_cb=None):
        progress_cb(IngestionProgress(phase="cloning", files_processed=0, total_files=0, message="cloning"))
        progress_cb(IngestionProgress(phase="done", files_processed=2, total_files=2, message="done"))
        return RepoMeta(
            repo_id="r1",
            url=url,
            commit_sha="abc123",
            collection_name="repo_r1",
            total_files=2,
            total_chunks=5,
        )

    monkeypatch.setattr("app.api.routes_repos.ingest_repo", fake_ingest_repo)

    with client.stream("POST", "/api/repos", json={"url": "https://github.com/x/y"}) as response:
        assert response.status_code == 200
        raw = "".join(response.iter_text())

    events = _parse_sse_events(raw)
    assert [name for name, _ in events] == ["progress", "progress", "complete"]
    assert events[-1][1]["repo_id"] == "r1"
    assert events[-1][1]["total_chunks"] == 5


def test_ingest_streams_error_event_on_app_error(monkeypatch):
    def fake_ingest_repo(url, progress_cb=None):
        raise RepoTooLargeError("too big")

    monkeypatch.setattr("app.api.routes_repos.ingest_repo", fake_ingest_repo)

    with client.stream("POST", "/api/repos", json={"url": "https://github.com/x/y"}) as response:
        raw = "".join(response.iter_text())

    events = _parse_sse_events(raw)
    assert events == [("error", {"error_code": "repo_too_large", "message": "too big"})]


def test_ingest_complete_event_includes_overview(monkeypatch):
    overview = RepoOverview(
        summary="Does X.",
        languages=["python"],
        key_folders=["app"],
        entry_points=["app/main.py"],
        mermaid_diagram="flowchart TD\n  A --> B",
        suggested_questions=["What does this do?"],
    )

    def fake_ingest_repo(url, progress_cb=None):
        return RepoMeta(
            repo_id="r1", url=url, commit_sha="abc123", collection_name="repo_r1",
            total_files=1, total_chunks=1, overview=overview,
        )

    monkeypatch.setattr("app.api.routes_repos.ingest_repo", fake_ingest_repo)

    with client.stream("POST", "/api/repos", json={"url": "https://github.com/x/y"}) as response:
        raw = "".join(response.iter_text())

    events = _parse_sse_events(raw)
    complete_data = events[-1][1]
    assert complete_data["overview"]["summary"] == "Does X."
    assert complete_data["overview"]["mermaid_diagram"] == "flowchart TD\n  A --> B"


def test_ingest_rate_limit_returns_429_after_threshold(monkeypatch):
    def fake_ingest_repo(url, progress_cb=None):
        return RepoMeta(
            repo_id="r1", url=url, commit_sha="abc123", collection_name="repo_r1",
            total_files=0, total_chunks=0,
        )

    monkeypatch.setattr("app.api.routes_repos.ingest_repo", fake_ingest_repo)

    from app.core.config import get_settings

    limit = int(get_settings().rate_limit_ingest.split("/")[0])
    for _ in range(limit):
        with client.stream("POST", "/api/repos", json={"url": "https://github.com/x/y"}) as response:
            assert response.status_code == 200
            "".join(response.iter_text())

    response = client.post("/api/repos", json={"url": "https://github.com/x/y"})
    assert response.status_code == 429
    assert response.json()["error_code"] == "rate_limit_exceeded"


def test_get_repo_returns_cached_detail(monkeypatch):
    overview = RepoOverview(
        summary="Does X.",
        languages=["python"],
        key_folders=["app"],
        entry_points=["app/main.py"],
        mermaid_diagram="flowchart TD\n  A --> B",
        suggested_questions=["What does this do?"],
    )
    meta = RepoMeta(
        repo_id="r3", url="https://github.com/x/y.git", commit_sha="abc", collection_name="repo_r3",
        total_files=2, total_chunks=4, overview=overview,
    )

    class FakeCache:
        def get(self, repo_id: str):
            return meta if repo_id == "r3" else None

    monkeypatch.setattr("app.api.routes_repos.IngestionCache", lambda *_args, **_kwargs: FakeCache())

    response = client.get("/api/repos/r3")
    assert response.status_code == 200
    body = response.json()
    assert body["repo_id"] == "r3"
    assert body["overview"]["summary"] == "Does X."


def test_get_repo_returns_404_for_unknown_repo(monkeypatch):
    class FakeCache:
        def get(self, _repo_id: str):
            return None

    monkeypatch.setattr("app.api.routes_repos.IngestionCache", lambda *_args, **_kwargs: FakeCache())

    response = client.get("/api/repos/doesnotexist")
    assert response.status_code == 404
    assert response.json()["error_code"] == "repo_not_ingested"
