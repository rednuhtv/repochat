from pydantic import BaseModel


class IngestRequest(BaseModel):
    url: str


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class CitationSchema(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    symbol_name: str | None
    code: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[CitationSchema]


class HistoryTurnSchema(BaseModel):
    question: str
    answer: str


class ChatHistoryResponse(BaseModel):
    session_id: str
    turns: list[HistoryTurnSchema]
