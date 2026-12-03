from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "RepoChat"
    environment: Literal["dev", "prod"] = "dev"
    log_level: str = "INFO"

    cors_origins: list[str] = ["http://localhost:5173"]

    # LLM provider selection
    llm_provider: Literal["gemini", "openai"] = "gemini"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    llm_request_timeout_seconds: float = 30.0

    # Embeddings
    embedding_model: str = "flax-sentence-embeddings/st-codesearch-distilroberta-base"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # Vector store
    qdrant_mode: Literal["local", "server"] = "local"
    qdrant_local_path: str = ".qdrant_data"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str | None = None

    # Rate limiting (per-IP, in-memory — see README "Design decisions")
    rate_limit_ingest: str = "10/hour"
    rate_limit_chat: str = "20/minute"

    # Ingestion limits
    max_repo_size_mb: int = 300
    max_file_size_kb: int = 500
    max_chunk_chars: int = 4000

    # Where shallow clones and the ingestion cache index live
    repo_cache_dir: str = ".repo_cache"
    embedding_batch_size: int = 32


@lru_cache
def get_settings() -> Settings:
    return Settings()
