from app.core.config import settings
from app.inference.adapters.openai_compatible import (
    OpenAICompatibleAdapter,
)


class VLLMAdapter(OpenAICompatibleAdapter):
    """Inference adapter for vLLM."""

    def __init__(self) -> None:
        super().__init__(
            adapter_key="vllm",
            base_url=settings.vllm_base_url,
            api_key=settings.vllm_api_key.get_secret_value(),
            timeout_seconds=settings.provider_timeout_seconds,
        )
