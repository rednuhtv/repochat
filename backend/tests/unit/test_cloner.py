import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from app.core.errors import IngestionError, RepoNotFoundOrPrivateError, RepoTooLargeError
from app.ingestion import cloner


def _completed(returncode: int, stdout: str = "") -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout, stderr="")


def test_resolve_head_commit_sha_parses_output():
    with patch("subprocess.run", return_value=_completed(0, "abc123\tHEAD\n")):
        assert cloner.resolve_head_commit_sha("https://github.com/x/y.git") == "abc123"


def test_resolve_head_commit_sha_raises_on_failure():
    with patch("subprocess.run", return_value=_completed(1)):
        with pytest.raises(RepoNotFoundOrPrivateError):
            cloner.resolve_head_commit_sha("https://github.com/x/y.git")


def test_resolve_head_commit_sha_raises_on_timeout():
    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="git", timeout=20)):
        with pytest.raises(RepoNotFoundOrPrivateError):
            cloner.resolve_head_commit_sha("https://github.com/x/y.git")


def test_clone_repo_raises_on_failed_clone(tmp_path: Path):
    dest = tmp_path / "repo"
    with patch("subprocess.run", return_value=_completed(128)):
        with pytest.raises(RepoNotFoundOrPrivateError):
            cloner.clone_repo("https://github.com/x/y.git", dest, max_repo_size_mb=300)
    assert not dest.exists()


def test_clone_repo_raises_on_timeout(tmp_path: Path):
    dest = tmp_path / "repo"
    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="git", timeout=120)):
        with pytest.raises(IngestionError):
            cloner.clone_repo("https://github.com/x/y.git", dest, max_repo_size_mb=300)
    assert not dest.exists()


def test_clone_repo_raises_when_over_size_limit(tmp_path: Path):
    dest = tmp_path / "repo"

    def fake_clone(*_args, **_kwargs):
        dest.mkdir(parents=True)
        (dest / "big.bin").write_bytes(b"x" * 2048)
        return _completed(0)

    with patch("subprocess.run", side_effect=fake_clone):
        with pytest.raises(RepoTooLargeError):
            cloner.clone_repo("https://github.com/x/y.git", dest, max_repo_size_mb=0)
    assert not dest.exists()
