import logging
from collections.abc import AsyncIterator
from functools import lru_cache

import httpx2
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
)
from openai.types.chat import ChatCompletionMessageParam

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class InferenceProviderError(Exception):
    """Raised when the inference provider cannot complete a request."""


class InferenceClient:
    """Asynchronous client for an OpenAI-compatible inference provider."""

    def __init__(self) -> None:
        settings = get_settings()

        timeout = httpx2.Timeout(
            timeout=settings.inference_read_timeout_seconds,
            connect=settings.inference_connect_timeout_seconds,
        )

        self._model = settings.inference_model

        self._client = AsyncOpenAI(
            base_url=settings.inference_base_url,
            api_key=settings.inference_api_key.get_secret_value(),
            timeout=timeout,
            max_retries=0,
        )

    async def check_connection(self) -> list[str]:
        """Return model identifiers exposed by the inference provider."""

        try:
            response = await self._client.models.list()
            return [model.id for model in response.data]

        except (APIConnectionError, APITimeoutError, APIStatusError) as exc:
            logger.warning("Inference provider health check failed: %s", exc)
            raise InferenceProviderError(
                "Could not connect to the inference provider."
            ) from exc

    async def stream_chat(
        self,
        messages: list[ChatCompletionMessageParam],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        """Stream generated text from the configured model."""

        selected_model = model or self._model

        try:
            stream = await self._client.chat.completions.create(
                model=selected_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )

            async for chunk in stream:
                if not chunk.choices:
                    continue

                content = chunk.choices[0].delta.content

                if isinstance(content, str) and content:
                    yield content

        except (APIConnectionError, APITimeoutError, APIStatusError) as exc:
            logger.exception("Inference generation failed.")
            raise InferenceProviderError(
                "The inference provider failed to generate a response."
            ) from exc

    async def close(self) -> None:
        """Close the underlying HTTP client."""

        await self._client.close()


@lru_cache
def get_inference_client() -> InferenceClient:
    """Return the shared inference client."""

    return InferenceClient()


async def close_inference_client() -> None:
    """Close and clear the shared inference client."""

    if get_inference_client.cache_info().currsize:
        client = get_inference_client()
        await client.close()
        get_inference_client.cache_clear()
