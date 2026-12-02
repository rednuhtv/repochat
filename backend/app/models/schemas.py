from pydantic import BaseModel


class IngestRequest(BaseModel):
    url: str


class RepoOverviewSchema(BaseModel):
    summary: str
    languages: list[str]
    key_folders: list[str]
    entry_points: list[str]
    mermaid_diagram: str
    suggested_questions: list[str]


class RepoDetailResponse(BaseModel):
    repo_id: str
    collection_name: str
    commit_sha: str
    total_files: int
    total_chunks: int
    overview: RepoOverviewSchema | None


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
