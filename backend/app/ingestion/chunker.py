from dataclasses import replace
from pathlib import Path

from tree_sitter_language_pack import get_parser

from app.ingestion.chunk_draft import ChunkDraft
from app.ingestion.parsers import fallback_parser, go_parser, java_parser, js_ts_parser, python_parser

_SYMBOL_NODE_TYPES: dict[str, dict[str, str]] = {
    "python": python_parser.SYMBOL_NODE_TYPES,
    "javascript": js_ts_parser.SYMBOL_NODE_TYPES,
    "typescript": js_ts_parser.SYMBOL_NODE_TYPES,
    "tsx": js_ts_parser.SYMBOL_NODE_TYPES,
    "java": java_parser.SYMBOL_NODE_TYPES,
    "go": go_parser.SYMBOL_NODE_TYPES,
}

_EXTENSION_TO_TS_LANGUAGE: dict[str, str] = {
    ".py": "python",
    **js_ts_parser.EXTENSION_TO_TS_LANGUAGE,
    ".java": "java",
    ".go": "go",
}


def chunk_file(relative_path: str, text: str, max_chunk_chars: int) -> list[ChunkDraft]:
    ext = Path(relative_path).suffix.lower()
    ts_language = _EXTENSION_TO_TS_LANGUAGE.get(ext)

    if ts_language:
        try:
            drafts = _chunk_with_tree_sitter(text, ts_language)
        except Exception:
            drafts = [replace(d, language=ext.lstrip(".") or "text") for d in fallback_parser.chunk(text)]
    else:
        language_label = ext.lstrip(".") or "text"
        drafts = [replace(d, language=language_label) for d in fallback_parser.chunk(text)]

    return [sub for draft in drafts for sub in _split_oversized(draft, max_chunk_chars)]


def _chunk_with_tree_sitter(text: str, ts_language: str) -> list[ChunkDraft]:
    symbol_node_types = _SYMBOL_NODE_TYPES[ts_language]
    code_bytes = text.encode("utf-8", errors="replace")
    tree = get_parser(ts_language).parse(code_bytes)

    spans: list[tuple[int, int, str, str | None]] = []

    def walk(node) -> None:
        if node.type in symbol_node_types:
            name_node = node.child_by_field_name("name")
            name = name_node.text.decode("utf-8", errors="replace") if name_node else None
            spans.append((node.start_point[0], node.end_point[0], symbol_node_types[node.type], name))
            return
        for child in node.children:
            walk(child)

    walk(tree.root_node)
    spans.sort(key=lambda s: s[0])

    lines = text.splitlines()
    drafts: list[ChunkDraft] = []
    cursor = 0
    for start, end, kind, name in spans:
        if start > cursor:
            _append_text_block(drafts, lines, cursor, start - 1, ts_language)
        _append_symbol_chunk(drafts, lines, start, end, kind, name, ts_language)
        cursor = max(cursor, end + 1)
    if cursor < len(lines):
        _append_text_block(drafts, lines, cursor, len(lines) - 1, ts_language)
    return drafts


def _append_symbol_chunk(
    drafts: list[ChunkDraft], lines: list[str], start0: int, end0: int, kind: str, name: str | None, language: str
) -> None:
    segment = lines[start0 : end0 + 1]
    if not any(line.strip() for line in segment):
        return
    drafts.append(
        ChunkDraft(
            language=language,
            kind=kind,  # type: ignore[arg-type]
            symbol_name=name,
            start_line=start0 + 1,
            end_line=end0 + 1,
            code="\n".join(segment),
        )
    )


def _append_text_block(drafts: list[ChunkDraft], lines: list[str], start0: int, end0: int, language: str) -> None:
    segment = lines[start0 : end0 + 1]
    if not any(line.strip() for line in segment):
        return
    drafts.append(
        ChunkDraft(
            language=language,
            kind="text_block",
            symbol_name=None,
            start_line=start0 + 1,
            end_line=end0 + 1,
            code="\n".join(segment),
        )
    )


def _split_oversized(draft: ChunkDraft, max_chars: int) -> list[ChunkDraft]:
    if len(draft.code) <= max_chars:
        return [draft]

    lines = draft.code.split("\n")
    out: list[ChunkDraft] = []
    buffer: list[str] = []
    buffer_start = draft.start_line
    buffer_len = 0
    line_no = draft.start_line

    for line in lines:
        if buffer and buffer_len + len(line) + 1 > max_chars:
            out.append(replace(draft, start_line=buffer_start, end_line=line_no - 1, code="\n".join(buffer)))
            buffer = []
            buffer_len = 0
            buffer_start = line_no
        buffer.append(line)
        buffer_len += len(line) + 1
        line_no += 1

    if buffer:
        out.append(replace(draft, start_line=buffer_start, end_line=line_no - 1, code="\n".join(buffer)))
    return out
