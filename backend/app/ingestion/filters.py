import os
from collections.abc import Iterator
from pathlib import Path

EXCLUDED_DIR_NAMES = {
    "node_modules", ".git", "dist", "build", "out", "target", "vendor",
    "__pycache__", ".venv", "venv", ".next", ".nuxt", "coverage",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", "bin", "obj", ".idea", ".vscode",
}

EXCLUDED_FILE_NAMES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "uv.lock",
    "Cargo.lock", "Gemfile.lock", "composer.lock", "go.sum", "Pipfile.lock",
}

BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".bmp", ".webp", ".avif",
    ".pdf", ".zip", ".tar", ".gz", ".7z", ".rar", ".exe", ".dll", ".so", ".dylib",
    ".bin", ".woff", ".woff2", ".ttf", ".eot", ".otf", ".mp4", ".mp3", ".mov",
    ".avi", ".class", ".jar", ".pyc", ".whl", ".db", ".sqlite", ".lock",
}


def iter_source_files(root: Path, max_file_size_kb: int) -> Iterator[Path]:
    max_bytes = max_file_size_kb * 1024
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIR_NAMES and not d.startswith(".")]
        for filename in filenames:
            if filename in EXCLUDED_FILE_NAMES:
                continue
            path = Path(dirpath) / filename
            if path.suffix.lower() in BINARY_EXTENSIONS:
                continue
            try:
                if path.stat().st_size > max_bytes or path.stat().st_size == 0:
                    continue
            except OSError:
                continue
            if _looks_binary(path):
                continue
            yield path


def _looks_binary(path: Path, sniff_bytes: int = 1024) -> bool:
    try:
        with path.open("rb") as f:
            chunk = f.read(sniff_bytes)
    except OSError:
        return True
    return b"\x00" in chunk
