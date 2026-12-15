from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ProviderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    provider_type: str
    adapter_key: str
    is_enabled: bool
    created_at: datetime
    updated_at: datetime


class ProviderListResponse(BaseModel):
    items: list[ProviderResponse]
    total: int


class ProviderHealthResponse(BaseModel):
    provider_id: UUID
    provider_name: str
    healthy: bool
    model_count: int
    error: str | None = None


class ProviderModelSyncResponse(BaseModel):
    provider_id: UUID
    discovered: int
    created: int
    updated: int
