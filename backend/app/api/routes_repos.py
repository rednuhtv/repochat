import asyncio
import threading
from collections.abc import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.api.sse import format_sse
from app.core.errors import AppError, IngestionError
from app.core.logging import get_logger
from app.ingestion.pipeline import ingest_repo
from app.models.domain import IngestionProgress, RepoMeta
from app.models.schemas import IngestRequest

router = APIRouter(prefix="/api/repos", tags=["repos"])
logger = get_logger(__name__)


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
            yield format_sse(
                "complete",
                {
                    "repo_id": meta.repo_id,
                    "collection_name": meta.collection_name,
                    "commit_sha": meta.commit_sha,
                    "total_files": meta.total_files,
                    "total_chunks": meta.total_chunks,
                },
            )
            return
        else:
            exc: AppError = payload  # type: ignore[assignment]
            yield format_sse("error", {"error_code": exc.error_code, "message": exc.message})
            return


@router.post("")
async def ingest(body: IngestRequest) -> StreamingResponse:
    return StreamingResponse(_stream_ingestion(body.url), media_type="text/event-stream")
