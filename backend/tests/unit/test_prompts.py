from app.graph.memory import Turn
from app.graph.prompts import build_code_prompt, build_rewrite_prompt, format_history
from app.models.domain import RetrievedChunk


def test_format_history_empty():
    assert format_history([]) == ""


def test_format_history_formats_turns():
    history = [Turn(question="q1", answer="a1")]
    formatted = format_history(history)
    assert "User: q1" in formatted
    assert "Assistant: a1" in formatted


def test_format_history_caps_to_recent_turns():
    history = [Turn(question=f"q{i}", answer=f"a{i}") for i in range(10)]
    formatted = format_history(history)
    assert "q9" in formatted
    assert "q0" not in formatted


def test_build_rewrite_prompt_without_history_returns_bare_question():
    assert build_rewrite_prompt("how does login work", []) == "how does login work"


def test_build_rewrite_prompt_with_history_includes_conversation():
    history = [Turn(question="what is Value", answer="Value is a class in engine.py")]
    prompt = build_rewrite_prompt("how does it do backprop", history)
    assert "Conversation so far" in prompt
    assert "Value is a class" in prompt
    assert "how does it do backprop" in prompt


def _chunk() -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id="c1",
        score=1.0,
        file_path="app/auth.py",
        language="python",
        kind="function",
        symbol_name="login",
        start_line=1,
        end_line=2,
        code="def login(): ...",
    )


def test_build_code_prompt_includes_snippet_and_question():
    prompt = build_code_prompt("how does login work", [_chunk()], [])
    assert "app/auth.py" in prompt
    assert "def login" in prompt
    assert "how does login work" in prompt
    assert "Conversation so far" not in prompt


def test_build_code_prompt_includes_history_when_present():
    history = [Turn(question="q1", answer="a1")]
    prompt = build_code_prompt("follow up question", [_chunk()], history)
    assert "Conversation so far" in prompt
    assert "q1" in prompt
