import asyncio
import threading
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.sse import format_sse
from app.core.config import get_settings
from app.core.errors import AppError, IngestionError, RepoNotIngestedError
from app.core.logging import get_logger
from app.core.rate_limit import limiter
from app.ingestion.cache import IngestionCache
from app.ingestion.pipeline import ingest_repo
from app.models.domain import IngestionProgress, RepoMeta
from app.models.schemas import IngestRequest, RepoDetailResponse, RepoOverviewSchema

router = APIRouter(prefix="/api/repos", tags=["repos"])
logger = get_logger(__name__)


def _to_repo_detail(meta: RepoMeta) -> RepoDetailResponse:
    overview = (
        RepoOverviewSchema(
            summary=meta.overview.summary,
            languages=meta.overview.languages,
            key_folders=meta.overview.key_folders,
            entry_points=meta.overview.entry_points,
            mermaid_diagram=meta.overview.mermaid_diagram,
            suggested_questions=meta.overview.suggested_questions,
        )
        if meta.overview
        else None
    )
    return RepoDetailResponse(
        repo_id=meta.repo_id,
        collection_name=meta.collection_name,
        commit_sha=meta.commit_sha,
        total_files=meta.total_files,
        total_chunks=meta.total_chunks,
        overview=overview,
    )


async def _stream_ingestion(url: str) -> AsyncIterator[str]:
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[tuple[str, object]] = asyncio.Queue()

    def on_progress(progress: IngestionProgress) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, ("progress", progress))

    def run_ingestion() -> None:
        try:
            meta = ingest_repo(url, progress_cb=on_progress)
            loop.call_soon_threadsafe(queue.put_nowait, ("complete", meta))
        except AppError as exc:
            loop.call_soon_threadsafe(queue.put_nowait, ("error", exc))
        except Exception as exc:  # noqa: BLE001 - surface unexpected failures as a stream event, not a crash
            logger.error("ingestion_unexpected_error", url=url, error=str(exc))
            loop.call_soon_threadsafe(queue.put_nowait, ("error", IngestionError(f"Ingestion failed: {exc}")))

    threading.Thread(target=run_ingestion, daemon=True).start()

    while True:
        kind, payload = await queue.get()
        if kind == "progress":
            progress: IngestionProgress = payload  # type: ignore[assignment]
            yield format_sse(
                "progress",
                {
                    "phase": progress.phase,
                    "files_processed": progress.files_processed,
                    "total_files": progress.total_files,
                    "message": progress.message,
                },
            )
        elif kind == "complete":
            meta: RepoMeta = payload  # type: ignore[assignment]
            yield format_sse("complete", _to_repo_detail(meta).model_dump())
            return
        else:
            exc: AppError = payload  # type: ignore[assignment]
            yield format_sse("error", {"error_code": exc.error_code, "message": exc.message})
            return


@router.post("")
@limiter.limit(get_settings().rate_limit_ingest)
async def ingest(request: Request, body: IngestRequest) -> StreamingResponse:
    return StreamingResponse(_stream_ingestion(body.url), media_type="text/event-stream")


@router.get("/{repo_id}", response_model=RepoDetailResponse)
async def get_repo(repo_id: str) -> RepoDetailResponse:
    cache = IngestionCache(Path(get_settings().repo_cache_dir))
    meta = cache.get(repo_id)
    if meta is None:
        raise RepoNotIngestedError(f"Repo '{repo_id}' has not been ingested yet")
    return _to_repo_detail(meta)
