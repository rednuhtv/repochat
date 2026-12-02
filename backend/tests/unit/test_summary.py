from pathlib import Path

from app.core.errors import MissingAPIKeyError
from app.ingestion import summary
from app.models.domain import Chunk


def _chunk(file_path: str, language: str) -> Chunk:
    return Chunk(
        chunk_id="c1",
        repo_id="r1",
        file_path=file_path,
        language=language,
        kind="function",
        symbol_name="f",
        start_line=1,
        end_line=2,
        code="pass",
    )


def test_clean_mermaid_strips_code_fences():
    raw = "```mermaid\nflowchart TD\n  A --> B\n```"
    assert summary._clean_mermaid(raw) == "flowchart TD\n  A --> B"


def test_clean_mermaid_passes_through_bare_diagram():
    raw = "flowchart TD\n  A --> B"
    assert summary._clean_mermaid(raw) == raw


def test_parse_questions_strips_numbering_and_bullets():
    raw = "1. What does this do?\n- How is it organized?\n* Where is the entry point?\n"
    assert summary._parse_questions(raw) == [
        "What does this do?",
        "How is it organized?",
        "Where is the entry point?",
    ]


def test_parse_questions_caps_at_five():
    raw = "\n".join(f"Question {i}?" for i in range(10))
    assert len(summary._parse_questions(raw)) == 5


def test_top_level_folders(tmp_path: Path):
    paths = [tmp_path / "src" / "app.py", tmp_path / "tests" / "test_app.py", tmp_path / "README.md"]
    folders = summary._top_level_folders(paths, tmp_path)
    assert folders == ["src", "tests"]


def test_find_entry_points(tmp_path: Path):
    paths = [tmp_path / "app" / "main.py", tmp_path / "app" / "utils.py", tmp_path / "index.js"]
    entry_points = summary._find_entry_points(paths, tmp_path)
    assert set(entry_points) == {"app/main.py", "index.js"}


def test_main_languages_counts_and_orders():
    chunks = [_chunk("a.py", "python"), _chunk("b.py", "python"), _chunk("c.js", "javascript")]
    assert summary._main_languages(chunks) == ["python", "javascript"]


def test_generate_overview_falls_back_without_api_key(monkeypatch, tmp_path: Path):
    def raise_missing_key():
        raise MissingAPIKeyError("no key")

    monkeypatch.setattr(summary, "get_llm_provider", raise_missing_key)

    overview = summary.generate_overview("owner/repo", tmp_path, [], [])
    assert overview.summary == ""
    assert overview.mermaid_diagram == ""
    assert overview.suggested_questions == summary._default_questions()


def test_generate_overview_uses_llm_when_available(monkeypatch, tmp_path: Path):
    class FakeLLM:
        async def complete(self, system: str, _user: str) -> str:
            if "flowchart" in system.lower() or "mermaid" in system.lower():
                return "```mermaid\nflowchart TD\n  A --> B\n```"
            if "starter questions" in system.lower():
                return "1. What does this do?\n2. Where is the entry point?"
            return "This repo does X using Python."

    monkeypatch.setattr(summary, "get_llm_provider", lambda: FakeLLM())

    paths = [tmp_path / "app" / "main.py"]
    chunks = [_chunk("app/main.py", "python")]
    overview = summary.generate_overview("owner/repo", tmp_path, paths, chunks)

    assert overview.summary == "This repo does X using Python."
    assert overview.mermaid_diagram == "flowchart TD\n  A --> B"
    assert overview.suggested_questions == ["What does this do?", "Where is the entry point?"]
    assert overview.languages == ["python"]
