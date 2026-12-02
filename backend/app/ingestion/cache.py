import json
from dataclasses import asdict
from pathlib import Path

from app.models.domain import RepoMeta, RepoOverview


class IngestionCache:
    """A small JSON index of ingested repos, keyed by repo_id.

    Qdrant is the source of truth for whether a collection's data exists;
    this index just avoids re-deriving metadata (url, counts) for a repo
    that's already been ingested.
    """

    def __init__(self, cache_dir: Path):
        self._index_path = cache_dir / "index.json"
        cache_dir.mkdir(parents=True, exist_ok=True)

    def get(self, repo_id: str) -> RepoMeta | None:
        entries = self._read()
        entry = entries.get(repo_id)
        if entry is None:
            return None
        overview_data = entry.get("overview")
        overview = RepoOverview(**overview_data) if overview_data else None
        return RepoMeta(**{**entry, "overview": overview})

    def put(self, meta: RepoMeta) -> None:
        entries = self._read()
        entries[meta.repo_id] = asdict(meta)
        self._index_path.write_text(json.dumps(entries, indent=2))

    def _read(self) -> dict:
        if not self._index_path.exists():
            return {}
        try:
            return json.loads(self._index_path.read_text())
        except json.JSONDecodeError:
            return {}
