from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ChatMessage:
    role: str
    content: str


@dataclass(frozen=True, slots=True)
class ProviderModel:
    identifier: str
    owned_by: str | None = None


@dataclass(frozen=True, slots=True)
class ProviderHealth:
    healthy: bool
    provider: str
    model_count: int = 0
    error: str | None = None


@dataclass(frozen=True, slots=True)
class StreamChunk:
    content: str = ""
    finish_reason: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
