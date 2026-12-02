from dataclasses import dataclass

from app.models.domain import ChunkKind


@dataclass(frozen=True)
class ChunkDraft:
    """A chunk before it's assigned a repo_id/chunk_id by the ingestion pipeline."""

    language: str
    kind: ChunkKind
    symbol_name: str | None
    start_line: int
    end_line: int
    code: str
