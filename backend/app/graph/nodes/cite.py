from app.graph.state import ChatState, Citation


def attach_citations(state: ChatState) -> dict:
    if state.get("classification") == "greeting_or_offtopic":
        return {"citations": []}

    citations: list[Citation] = [
        {
            "file_path": c.file_path,
            "start_line": c.start_line,
            "end_line": c.end_line,
            "symbol_name": c.symbol_name,
            "code": c.code,
        }
        for c in state.get("reranked", [])
    ]
    return {"citations": citations}
