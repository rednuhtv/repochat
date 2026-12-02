from collections.abc import Callable
from pathlib import Path

from app.core.config import get_settings
from app.ingestion import cloner
from app.ingestion.cache import IngestionCache
from app.ingestion.chunker import chunk_file
from app.ingestion.filters import iter_source_files
from app.ingestion.summary import generate_overview
from app.models.domain import Chunk, IngestionPhase, IngestionProgress, RepoMeta
from app.retrieval.embeddings import get_embedding_provider
from app.retrieval.vector_store import get_vector_store
from app.utils.github import parse_github_url
from app.utils.hashing import chunk_id_for, repo_id_for

ProgressCallback = Callable[[IngestionProgress], None]


def ingest_repo(url: str, progress_cb: ProgressCallback | None = None) -> RepoMeta:
    settings = get_settings()
    cache = IngestionCache(Path(settings.repo_cache_dir))
    vector_store = get_vector_store()

    def report(phase: IngestionPhase, processed: int = 0, total: int = 0, message: str = "") -> None:
        if progress_cb:
            progress_cb(IngestionProgress(phase=phase, files_processed=processed, total_files=total, message=message))

    report("resolving", message=f"Resolving {url}")
    ref = parse_github_url(url)
    commit_sha = cloner.resolve_head_commit_sha(ref.clone_url)
    repo_id = repo_id_for(ref.slug, commit_sha)
    collection_name = f"repo_{repo_id}"

    cached = cache.get(repo_id)
    if cached is not None and vector_store.collection_exists(collection_name):
        report("cached", message=f"Already ingested as {collection_name}")
        return cached

    dest_dir = Path(settings.repo_cache_dir) / repo_id
    report("cloning", message=f"Cloning {ref.slug}@{commit_sha[:7]}")
    cloner.clone_repo(ref.clone_url, dest_dir, settings.max_repo_size_mb)

    try:
        paths = list(iter_source_files(dest_dir, settings.max_file_size_kb))
        total_files = len(paths)
        chunks: list[Chunk] = []

        for i, path in enumerate(paths):
            relative_path = path.relative_to(dest_dir).as_posix()
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if not text.strip():
                continue
            for draft in chunk_file(relative_path, text, settings.max_chunk_chars):
                chunks.append(
                    Chunk(
                        chunk_id=chunk_id_for(repo_id, relative_path, draft.start_line, draft.end_line),
                        repo_id=repo_id,
                        file_path=relative_path,
                        language=draft.language,
                        kind=draft.kind,
                        symbol_name=draft.symbol_name,
                        start_line=draft.start_line,
                        end_line=draft.end_line,
                        code=draft.code,
                    )
                )
            report("chunking", i + 1, total_files, message=relative_path)

        report("embedding", 0, len(chunks), message=f"Embedding {len(chunks)} chunks")
        embedder = get_embedding_provider()
        vectors = embedder.embed([c.code for c in chunks], batch_size=settings.embedding_batch_size)

        report("indexing", message=f"Indexing into {collection_name}")
        vector_store.ensure_collection(collection_name, embedder.dimension)
        batch_size = 128
        for start in range(0, len(chunks), batch_size):
            batch_chunks = chunks[start : start + batch_size]
            batch_vectors = vectors[start : start + batch_size]
            vector_store.upsert_chunks(collection_name, batch_chunks, batch_vectors)

        report("summarizing", message="Generating repo overview")
        overview = generate_overview(ref.slug, dest_dir, paths, chunks)

        meta = RepoMeta(
            repo_id=repo_id,
            url=ref.clone_url,
            commit_sha=commit_sha,
            collection_name=collection_name,
            total_files=total_files,
            total_chunks=len(chunks),
            overview=overview,
        )
        cache.put(meta)
        report("done", total_files, total_files, message="Ingestion complete")
        return meta
    finally:
        cloner.cleanup_repo(dest_dir)
