from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def normalize_datetime(value: datetime) -> datetime:
    """Normalize database datetimes to timezone-aware UTC."""

    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)


class ConversationCreate(BaseModel):
    """Request body for creating a conversation."""

    title: str = Field(
        default="New conversation",
        min_length=1,
        max_length=255,
    )

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = value.strip()

        if not normalized:
            raise ValueError("Conversation title cannot be empty.")

        return normalized


class ConversationUpdate(BaseModel):
    """Request body for updating a conversation."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    status: Literal["active", "archived"] | None = None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized = value.strip()

        if not normalized:
            raise ValueError("Conversation title cannot be empty.")

        return normalized

    @model_validator(mode="after")
    def validate_update(self) -> ConversationUpdate:
        if self.title is None and self.status is None:
            raise ValueError("At least one field must be provided.")

        return self


class ConversationResponse(BaseModel):
    """Public conversation information."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    status: str
    last_message_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @field_validator(
        "last_message_at",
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

        return normalize_datetime(value)


class ConversationListResponse(BaseModel):
    """Paginated conversation list."""

    items: list[ConversationResponse]
    total: int
    limit: int
    offset: int
