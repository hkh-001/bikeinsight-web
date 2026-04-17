from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AIAskRequest(BaseModel):
    page: str
    filters: dict[str, Any] = Field(default_factory=dict)
    question: str
    visible_widgets: list[str] = Field(default_factory=list)
    context_payload: dict[str, Any] = Field(default_factory=dict)


class AISummaryRequest(BaseModel):
    page: str
    filters: dict[str, Any] = Field(default_factory=dict)
    context_payload: dict[str, Any] = Field(default_factory=dict)


class AIExplainChartRequest(BaseModel):
    page: str
    chart_id: str
    chart_type: str
    chart_title: str
    filters: dict[str, Any] = Field(default_factory=dict)
    chart_payload: dict[str, Any] = Field(default_factory=dict)
