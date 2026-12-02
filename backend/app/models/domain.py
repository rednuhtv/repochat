from dataclasses import dataclass
from typing import Literal

ChunkKind = Literal["function", "class", "method", "text_block"]
IngestionPhase = Literal["resolving", "cloning", "chunking", "embedding", "indexing", "cached", "done"]


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    repo_id: str
    file_path: str
    language: str
    kind: ChunkKind
    symbol_name: str | None
    start_line: int
    end_line: int
    code: str


@dataclass(frozen=True)
class RepoMeta:
    repo_id: str
    url: str
    commit_sha: str
    collection_name: str
    total_files: int
    total_chunks: int


@dataclass(frozen=True)
class IngestionProgress:
    phase: IngestionPhase
    files_processed: int
    total_files: int
    message: str


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    score: float
    file_path: str
    language: str
    kind: ChunkKind
    symbol_name: str | None
    start_line: int
    end_line: int
    code: str
