import asyncio
import re
from collections import Counter
from pathlib import Path

from app.core.errors import MissingAPIKeyError
from app.llm.base import LLMError, LLMProvider
from app.llm.factory import get_llm_provider
from app.models.domain import Chunk, RepoOverview

SUMMARY_SYSTEM_PROMPT = (
    "You are an expert software engineer writing a brief orientation for someone opening this "
    "repository for the first time. Using the provided context, write 2-4 sentences covering what "
    "the project does, its main languages/frameworks, and where to start reading. Be concrete and "
    "avoid generic filler."
)

DIAGRAM_SYSTEM_PROMPT = (
    "You generate a Mermaid flowchart diagramming a codebase's main modules/folders and how they "
    "connect (e.g. API -> service -> database, or frontend -> backend -> store). "
    "Respond with ONLY a Mermaid diagram starting with 'flowchart TD', using short node labels "
    "based on the real folder/file names given. No explanation, no markdown code fences."
)

QUESTIONS_SYSTEM_PROMPT = (
    "You write starter questions a new contributor might ask a chatbot about this specific "
    "repository, to help them explore the code. Write exactly 5 short, specific questions, one per "
    "line, no numbering, no bullets, each grounded in the actual file/folder names given."
)

_README_CANDIDATES = ["README.md", "README.rst", "README.txt", "readme.md"]
_ENTRY_POINT_NAMES = {
    "main.py", "app.py", "manage.py", "wsgi.py", "asgi.py",
    "index.js", "index.ts", "server.js", "server.ts",
    "main.go", "Main.java", "Application.java",
}
_README_PREVIEW_CHARS = 2000
_MAX_KEY_FOLDERS = 8
_MAX_ENTRY_POINTS = 5


def generate_overview(slug: str, dest_dir: Path, paths: list[Path], chunks: list[Chunk]) -> RepoOverview:
    main_languages = _main_languages(chunks)
    key_folders = _top_level_folders(paths, dest_dir)
    entry_points = _find_entry_points(paths, dest_dir)
    readme_text = _read_first_existing(dest_dir, _README_CANDIDATES)
    context = _build_context(slug, main_languages, key_folders, entry_points, readme_text)

    fallback = RepoOverview(
        summary="",
        languages=main_languages,
        key_folders=key_folders,
        entry_points=entry_points,
        mermaid_diagram="",
        suggested_questions=_default_questions(),
    )

    try:
        llm = get_llm_provider()
    except MissingAPIKeyError:
        return fallback

    try:
        summary, diagram_raw, questions_raw = asyncio.run(_generate_texts(llm, context))
    except LLMError:
        return fallback

    return RepoOverview(
        summary=summary.strip(),
        languages=main_languages,
        key_folders=key_folders,
        entry_points=entry_points,
        mermaid_diagram=_clean_mermaid(diagram_raw),
        suggested_questions=_parse_questions(questions_raw) or _default_questions(),
    )


async def _generate_texts(llm: LLMProvider, context: str) -> tuple[str, str, str]:
    return await asyncio.gather(
        llm.complete(SUMMARY_SYSTEM_PROMPT, context),
        llm.complete(DIAGRAM_SYSTEM_PROMPT, context),
        llm.complete(QUESTIONS_SYSTEM_PROMPT, context),
    )


def _build_context(
    slug: str, languages: list[str], key_folders: list[str], entry_points: list[str], readme_text: str
) -> str:
    return (
        f"Repository: {slug}\n"
        f"Main languages: {', '.join(languages) or 'unknown'}\n"
        f"Top-level folders: {', '.join(key_folders) or 'none'}\n"
        f"Likely entry points: {', '.join(entry_points) or 'none found'}\n"
        f"README excerpt:\n{readme_text[:_README_PREVIEW_CHARS] or '(no README found)'}"
    )


def _main_languages(chunks: list[Chunk]) -> list[str]:
    counts = Counter(c.language for c in chunks if c.language)
    return [lang for lang, _ in counts.most_common(5)]


def _top_level_folders(paths: list[Path], dest_dir: Path) -> list[str]:
    folders = {p.relative_to(dest_dir).parts[0] for p in paths if len(p.relative_to(dest_dir).parts) > 1}
    return sorted(folders)[:_MAX_KEY_FOLDERS]


def _find_entry_points(paths: list[Path], dest_dir: Path) -> list[str]:
    hits = [
        rel
        for p in paths
        if (rel := p.relative_to(dest_dir).as_posix()) and Path(rel).name in _ENTRY_POINT_NAMES
    ]
    return hits[:_MAX_ENTRY_POINTS]


def _read_first_existing(dest_dir: Path, names: list[str]) -> str:
    for name in names:
        candidate = dest_dir / name
        if candidate.exists():
            try:
                return candidate.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
    return ""


def _clean_mermaid(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:mermaid)?\n?", "", text)
    text = re.sub(r"\n?```$", "", text)
    return text.strip()


def _parse_questions(text: str) -> list[str]:
    questions = []
    for line in text.splitlines():
        cleaned = re.sub(r"^[\s\-*\d.)]+", "", line).strip()
        if cleaned:
            questions.append(cleaned)
    return questions[:5]


def _default_questions() -> list[str]:
    return [
        "What does this repository do?",
        "What are the main entry points?",
        "How is the code organized?",
        "What are the key dependencies?",
    ]
