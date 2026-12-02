from collections.abc import AsyncIterator

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.errors import AppError


class LLMError(AppError):
    status_code = 502
    error_code = "llm_provider_error"


class LLMProvider:
    """Thin wrapper around a LangChain chat model.

    Keeps graph nodes decoupled from LangChain's model classes and maps
    provider failures (bad key, rate limit, network) to our own AppError
    taxonomy instead of leaking library-specific exceptions.
    """

    def __init__(self, chat_model: BaseChatModel, provider_name: str):
        self._chat_model = chat_model
        self.provider_name = provider_name

    async def complete(self, system: str, user: str) -> str:
        try:
            result = await self._chat_model.ainvoke(
                [SystemMessage(content=system), HumanMessage(content=user)]
            )
        except Exception as exc:
            raise LLMError(f"{self.provider_name} request failed: {exc}") from exc
        return str(result.content)

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        try:
            async for chunk in self._chat_model.astream(
                [SystemMessage(content=system), HumanMessage(content=user)]
            ):
                if chunk.content:
                    yield str(chunk.content)
        except Exception as exc:
            raise LLMError(f"{self.provider_name} request failed: {exc}") from exc
