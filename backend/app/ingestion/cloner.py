import os
import shutil
import subprocess
from pathlib import Path

from app.core.errors import IngestionError, RepoNotFoundOrPrivateError, RepoTooLargeError

# Disable interactive auth prompts so a private/nonexistent repo fails fast instead of hanging.
_GIT_ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
_CLONE_TIMEOUT_SECONDS = 120
_LS_REMOTE_TIMEOUT_SECONDS = 20


def resolve_head_commit_sha(clone_url: str) -> str:
    try:
        result = subprocess.run(
            ["git", "ls-remote", clone_url, "HEAD"],
            capture_output=True,
            text=True,
            timeout=_LS_REMOTE_TIMEOUT_SECONDS,
            env=_GIT_ENV,
        )
    except subprocess.TimeoutExpired as exc:
        raise RepoNotFoundOrPrivateError(f"Timed out contacting {clone_url}") from exc

    if result.returncode != 0 or not result.stdout.strip():
        raise RepoNotFoundOrPrivateError(
            f"Could not read '{clone_url}', as it may be private, deleted, or misspelled"
        )
    return result.stdout.split()[0]


def clone_repo(clone_url: str, dest_dir: Path, max_repo_size_mb: int) -> None:
    dest_dir.parent.mkdir(parents=True, exist_ok=True)
    try:
        result = subprocess.run(
            ["git", "clone", "--depth", "1", "--single-branch", clone_url, str(dest_dir)],
            capture_output=True,
            text=True,
            timeout=_CLONE_TIMEOUT_SECONDS,
            env=_GIT_ENV,
        )
    except subprocess.TimeoutExpired as exc:
        shutil.rmtree(dest_dir, ignore_errors=True)
        raise IngestionError(f"Cloning '{clone_url}' timed out") from exc

    if result.returncode != 0:
        shutil.rmtree(dest_dir, ignore_errors=True)
        raise RepoNotFoundOrPrivateError(
            f"Could not clone '{clone_url}', as it may be private, deleted, or misspelled"
        )

    size_mb = _dir_size_bytes(dest_dir) / (1024 * 1024)
    if size_mb > max_repo_size_mb:
        shutil.rmtree(dest_dir, ignore_errors=True)
        raise RepoTooLargeError(
            f"Repository is {size_mb:.0f}MB, which exceeds the {max_repo_size_mb}MB limit"
        )


def cleanup_repo(dest_dir: Path) -> None:
    shutil.rmtree(dest_dir, ignore_errors=True)


def _dir_size_bytes(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
