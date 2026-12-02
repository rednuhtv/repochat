import json

from fastapi.testclient import TestClient

from app.core.errors import RepoTooLargeError
from app.main import app
from app.models.domain import IngestionProgress, RepoMeta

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
