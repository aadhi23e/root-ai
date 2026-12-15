from app.core.config import settings
from app.inference.adapters.openai_compatible import (
    OpenAICompatibleAdapter,
)


class OllamaAdapter(OpenAICompatibleAdapter):
    """Inference adapter for Ollama's OpenAI-compatible API."""

    def __init__(self) -> None:
        super().__init__(
            adapter_key="ollama",
            base_url=settings.ollama_base_url,
            api_key=settings.ollama_api_key.get_secret_value(),
            timeout_seconds=settings.provider_timeout_seconds,
        )
