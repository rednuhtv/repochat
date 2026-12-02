from app.ingestion.chunk_draft import ChunkDraft

LINES_PER_BLOCK = 120


def chunk(text: str) -> list[ChunkDraft]:
    lines = text.splitlines()
    drafts: list[ChunkDraft] = []
    for block_start in range(0, len(lines), LINES_PER_BLOCK):
        block_lines = lines[block_start : block_start + LINES_PER_BLOCK]
        if not any(line.strip() for line in block_lines):
            continue
        drafts.append(
            ChunkDraft(
                language="",
                kind="text_block",
                symbol_name=None,
                start_line=block_start + 1,
                end_line=block_start + len(block_lines),
                code="\n".join(block_lines),
            )
        )
    return drafts
