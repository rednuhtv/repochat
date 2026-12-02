from functools import lru_cache

from app.core.config import Settings, get_settings
from app.core.errors import MissingAPIKeyError
from app.llm import gemini_provider, openai_provider
from app.llm.base import LLMProvider


def _build_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider == "gemini":
        if not settings.gemini_api_key:
            raise MissingAPIKeyError(
                "GEMINI_API_KEY is not set. Get a free key at "
                "https://aistudio.google.com/apikey and add it to backend/.env"
            )
        return LLMProvider(gemini_provider.build_chat_model(settings), provider_name="gemini")

    if not settings.openai_api_key:
        raise MissingAPIKeyError("OPENAI_API_KEY is not set. Add it to backend/.env")
    return LLMProvider(openai_provider.build_chat_model(settings), provider_name="openai")


@lru_cache
def get_llm_provider() -> LLMProvider:
    return _build_provider(get_settings())
