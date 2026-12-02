from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str


class CitationSchema(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    symbol_name: str | None
    code: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[CitationSchema]
