"""CLI for testing the ingestion pipeline without the API.

Usage:
    uv run python scripts/ingest_cli.py <github-url>
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.errors import AppError
from app.ingestion.pipeline import ingest_repo
from app.models.domain import IngestionProgress


def on_progress(progress: IngestionProgress) -> None:
    if progress.total_files:
        print(f"[{progress.phase:>9}] {progress.files_processed}/{progress.total_files}  {progress.message}")
    else:
        print(f"[{progress.phase:>9}] {progress.message}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest a public GitHub repo into RepoChat's vector store")
    parser.add_argument("url", help="e.g. https://github.com/owner/repo")
    args = parser.parse_args()

    start = time.monotonic()
    try:
        meta = ingest_repo(args.url, progress_cb=on_progress)
    except AppError as exc:
        print(f"ERROR [{exc.error_code}]: {exc.message}", file=sys.stderr)
        sys.exit(1)

    elapsed = time.monotonic() - start
    print()
    print("Ingestion summary")
    print("------------------")
    print(f"repo_id:          {meta.repo_id}")
    print(f"collection:       {meta.collection_name}")
    print(f"commit:           {meta.commit_sha}")
    print(f"files ingested:   {meta.total_files}")
    print(f"chunks indexed:   {meta.total_chunks}")
    print(f"elapsed:          {elapsed:.1f}s")


if __name__ == "__main__":
    main()
