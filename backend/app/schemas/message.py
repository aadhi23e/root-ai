from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MessageCreate(BaseModel):
    """Request body for creating a user message."""

    content: str = Field(min_length=1, max_length=100_000)

    @field_validator("content")
    @classmethod
    def normalize_content(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Message content cannot be empty.")
        return normalized


class MessageUpdate(BaseModel):
    """Request body for editing a user message."""

    content: str = Field(min_length=1, max_length=100_000)

    @field_validator("content")
    @classmethod
    def normalize_content(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Message content cannot be empty.")
        return normalized


class MessageResponse(BaseModel):
    """Public message information."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    role: str
    content: str
    status: str
    parent_message_id: UUID | None
    edited_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @field_validator(
        "edited_at",
        "created_at",
        "updated_at",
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


class MessageListResponse(BaseModel):
    """Paginated message list."""

    items: list[MessageResponse]
    total: int
    limit: int
    offset: int
