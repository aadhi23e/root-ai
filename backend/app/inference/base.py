from collections.abc import AsyncIterator
from typing import Protocol

from app.inference.schemas import (
    ChatMessage,
    ProviderHealth,
    ProviderModel,
    StreamChunk,
)


class InferenceProvider(Protocol):
    """Common interface implemented by inference providers."""

    adapter_key: str

    async def list_models(self) -> list[ProviderModel]:
        """Return models available from the provider."""

    async def check_health(self) -> ProviderHealth:
        """Check provider connectivity."""

    def stream_chat(
        self,
        *,
        model: str,
        messages: list[ChatMessage],
        temperature: float,
        max_output_tokens: int,
    ) -> AsyncIterator[StreamChunk]:
        """Stream a chat completion."""

    async def close(self) -> None:
        """Release provider resources."""
