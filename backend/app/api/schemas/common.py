from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


TimeGranularity = Literal["hour", "day", "week", "month"]


class FilterParams(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    time_granularity: TimeGranularity = "day"
    region_ids: list[str] = Field(default_factory=list)
    station_ids: list[str] = Field(default_factory=list)
    user_type: str | None = None
    bike_type: str | None = None
    top_n: int = 10


class MetaEnvelope(BaseModel):
    request_id: str
    filters: dict[str, Any]
    generated_at: datetime
    backend_mode: str


class ApiResponse(BaseModel):
    meta: MetaEnvelope
    data: Any


class ErrorEnvelope(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    error: ErrorEnvelope
