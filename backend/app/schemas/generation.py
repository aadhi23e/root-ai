from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GenerationRequest(BaseModel):
    """Request parameters for an AI response generation."""

    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=100_000)
    model_id: UUID
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_output_tokens: int = Field(default=1024, gt=0, le=32768)

    @field_validator("message")
    @classmethod
    def normalize_message(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Message content cannot be empty.")
        return normalized


class GenerationResponse(BaseModel):
    """Public generation information."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    provider_id: UUID
    model_id: UUID
    user_message_id: UUID | None
    assistant_message_id: UUID | None
    status: Literal[
        "queued",
        "running",
        "completed",
        "failed",
        "cancelled",
    ]
    temperature: float | None
    max_output_tokens: int | None
    input_tokens: int | None
    output_tokens: int | None
    finish_reason: str | None
    started_at: datetime | None
    first_token_at: datetime | None
    completed_at: datetime | None
    time_to_first_token_ms: int | None
    duration_ms: int | None
    error_code: str | None
    error_message: str | None
    created_at: datetime

    @field_validator(
        "started_at",
        "first_token_at",
        "completed_at",
        "created_at",
        mode="before",
    )
    @classmethod
    def normalize_timestamps(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class GenerationEventResponse(BaseModel):
    """A persisted generation event."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    generation_id: UUID
    sequence_number: int
    event_type: str
    payload: dict[str, object]
    created_at: datetime

    @field_validator("created_at", mode="before")
    @classmethod
    def normalize_created_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class GenerationEventListResponse(BaseModel):
    items: list[GenerationEventResponse]
    last_sequence: int
    has_more: bool


class GenerationListResponse(BaseModel):
    items: list[GenerationResponse]
    total: int
    limit: int
    offset: int
