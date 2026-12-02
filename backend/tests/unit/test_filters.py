from pathlib import Path

from app.ingestion.filters import iter_source_files


def _write(path: Path, content: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def test_skips_excluded_directories(tmp_path: Path):
    _write(tmp_path / "node_modules" / "pkg" / "index.js", "console.log(1)")
    _write(tmp_path / "src" / "app.js", "console.log(1)")

    found = {p.relative_to(tmp_path).as_posix() for p in iter_source_files(tmp_path, max_file_size_kb=500)}
    assert found == {"src/app.js"}


def test_skips_lock_files_and_binaries(tmp_path: Path):
    _write(tmp_path / "package-lock.json", "{}")
    _write(tmp_path / "logo.png", "binary")
    _write(tmp_path / "main.py", "print(1)")

    found = {p.name for p in iter_source_files(tmp_path, max_file_size_kb=500)}
    assert found == {"main.py"}


def test_skips_files_over_size_limit(tmp_path: Path):
    _write(tmp_path / "small.py", "x = 1")
    _write(tmp_path / "big.py", "x" * 2000)

    found = {p.name for p in iter_source_files(tmp_path, max_file_size_kb=1)}
    assert found == {"small.py"}


def test_skips_files_that_contain_null_bytes(tmp_path: Path):
    path = tmp_path / "weird.dat"
    path.write_bytes(b"abc\x00def")
    _write(tmp_path / "main.py", "print(1)")

    found = {p.name for p in iter_source_files(tmp_path, max_file_size_kb=500)}
    assert found == {"main.py"}


def test_skips_empty_files(tmp_path: Path):
    _write(tmp_path / "empty.py", "")
    _write(tmp_path / "main.py", "print(1)")

    found = {p.name for p in iter_source_files(tmp_path, max_file_size_kb=500)}
    assert found == {"main.py"}
