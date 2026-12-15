from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ModelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    provider_id: UUID
    model_identifier: str
    display_name: str
    context_window: int | None
    max_output_tokens: int | None
    supports_streaming: bool
    supports_tools: bool
    supports_vision: bool
    supports_reasoning: bool
    is_enabled: bool
    model_metadata: dict[str, object] | None
    created_at: datetime
    updated_at: datetime


class ModelListResponse(BaseModel):
    items: list[ModelResponse]
    total: int
