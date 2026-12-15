from app.inference.adapters import OllamaAdapter, VLLMAdapter
from app.inference.base import InferenceProvider
from app.inference.errors import ProviderError


class ProviderRegistry:
    """Central registry for configured inference providers."""

    def __init__(self) -> None:
        self._providers: dict[str, InferenceProvider] = {}

    def initialize(self) -> None:
        """Create the configured provider adapters."""

        if self._providers:
            return

        self._providers = {
            "vllm": VLLMAdapter(),
            "ollama": OllamaAdapter(),
        }

    def get(self, adapter_key: str) -> InferenceProvider:
        """Retrieve an adapter by its registered key."""

        provider = self._providers.get(adapter_key)

        if provider is None:
            raise ProviderError(
                f"Unsupported inference provider: {adapter_key}",
                code="unsupported_provider",
            )

        return provider

    def keys(self) -> list[str]:
        """Return registered adapter keys."""

        return list(self._providers)

    async def close(self) -> None:
        """Close all registered provider clients."""

        providers = list(self._providers.values())
        self._providers.clear()

        for provider in providers:
            await provider.close()


provider_registry = ProviderRegistry()
