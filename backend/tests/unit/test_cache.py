from pathlib import Path

from app.ingestion.cache import IngestionCache
from app.models.domain import RepoMeta, RepoOverview


def test_put_and_get_round_trips_meta_without_overview(tmp_path: Path):
    cache = IngestionCache(tmp_path)
    meta = RepoMeta(
        repo_id="r1", url="https://github.com/x/y.git", commit_sha="abc", collection_name="repo_r1",
        total_files=3, total_chunks=10,
    )
    cache.put(meta)
    assert cache.get("r1") == meta


def test_put_and_get_round_trips_meta_with_overview(tmp_path: Path):
    cache = IngestionCache(tmp_path)
    overview = RepoOverview(
        summary="Does X.",
        languages=["python"],
        key_folders=["app"],
        entry_points=["app/main.py"],
        mermaid_diagram="flowchart TD\n  A --> B",
        suggested_questions=["What does this do?"],
    )
    meta = RepoMeta(
        repo_id="r2", url="https://github.com/x/y.git", commit_sha="abc", collection_name="repo_r2",
        total_files=3, total_chunks=10, overview=overview,
    )
    cache.put(meta)

    fetched = cache.get("r2")
    assert fetched == meta
    assert fetched.overview.mermaid_diagram == "flowchart TD\n  A --> B"


def test_get_returns_none_for_unknown_repo(tmp_path: Path):
    cache = IngestionCache(tmp_path)
    assert cache.get("nope") is None
