
import logging
from collections.abc import AsyncIterator
from typing import cast

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    OpenAIError,
)
from openai.types.chat import ChatCompletionMessageParam

from app.inference.errors import ProviderError
from app.inference.schemas import (
    ChatMessage,
    ProviderHealth,
    ProviderModel,
    StreamChunk,
)

logger = logging.getLogger(__name__)


class OpenAICompatibleAdapter:
    """Adapter for providers exposing an OpenAI-compatible API."""

    adapter_key: str

    def __init__(
        self,
        *,
        adapter_key: str,
        base_url: str,
        api_key: str,
        timeout_seconds: float,
    ) -> None:
        self.adapter_key = adapter_key
        self._client = AsyncOpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=timeout_seconds,
            max_retries=0,
        )

    def _translate_error(self, error: OpenAIError) -> ProviderError:
        if isinstance(error, APITimeoutError):
            return ProviderError(
                "The inference provider timed out.",
                code="provider_timeout",
                retryable=True,
            )

        if isinstance(error, APIConnectionError):
            code = (
                "ollama_unavailable"
                if self.adapter_key == "ollama"
                else "provider_unavailable"
            )

            return ProviderError(
                "Could not connect to the inference provider.",
                code=code,
                retryable=True,
            )

        if isinstance(error, APIStatusError):
            status_code = error.status_code

            return ProviderError(
                f"The inference provider returned HTTP {status_code}.",
                code="provider_http_error",
                status_code=status_code,
                retryable=status_code == 429 or status_code >= 500,
            )

        return ProviderError(
            "The inference provider returned an unexpected error.",
            code="provider_error",
        )

    async def list_models(self) -> list[ProviderModel]:
        """Discover models exposed by the provider."""

        try:
            response = await self._client.models.list()

            return [
                ProviderModel(
                    identifier=model.id,
                    owned_by=model.owned_by,
                )
                for model in response.data
            ]

        except OpenAIError as error:
            raise self._translate_error(error) from error

    async def check_health(self) -> ProviderHealth:
        """Check provider connectivity."""

        try:
            models = await self.list_models()

            return ProviderHealth(
                healthy=True,
                provider=self.adapter_key,
                model_count=len(models),
            )

        except ProviderError as error:
            return ProviderHealth(
                healthy=False,
                provider=self.adapter_key,
                error=error.code,
            )

    async def stream_chat(
        self,
        *,
        model: str,
        messages: list[ChatMessage],
        temperature: float,
        max_output_tokens: int,
    ) -> AsyncIterator[StreamChunk]:
        """Stream a completion and close the HTTP stream on every exit path."""

        message_params = cast(
            list[ChatCompletionMessageParam],
            [
                {
                    "role": message.role,
                    "content": message.content,
                }
                for message in messages
            ],
        )

        stream = None

        try:
            stream = await self._client.chat.completions.create(
                model=model,
                messages=message_params,
                temperature=temperature,
                max_tokens=max_output_tokens,
                stream=True,
                stream_options={"include_usage": True},
            )

            async for chunk in stream:
                if chunk.usage is not None:
                    yield StreamChunk(
                        input_tokens=chunk.usage.prompt_tokens,
                        output_tokens=chunk.usage.completion_tokens,
                    )
                    continue

                if not chunk.choices:
                    continue

                choice = chunk.choices[0]
                content = choice.delta.content

                yield StreamChunk(
                    content=content if isinstance(content, str) else "",
                    finish_reason=choice.finish_reason,
                )

        except OpenAIError as error:
            raise self._translate_error(error) from error

        finally:
            if stream is not None:
                try:
                    await stream.close()
                except Exception:
                    logger.warning(
                        "Failed to close %s provider response stream.",
                        self.adapter_key,
                        exc_info=True,
                    )

    async def close(self) -> None:
        """Close the underlying asynchronous HTTP client."""

        await self._client.close()
