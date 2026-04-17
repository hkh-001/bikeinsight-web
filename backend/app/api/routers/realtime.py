from __future__ import annotations

from fastapi import APIRouter, Query

from app.api.schemas.common import ApiResponse
from app.repositories.data_repository import repository
from app.services.analytics_service import analytics_service
from app.utils.filters import build_meta

router = APIRouter(prefix="/api/realtime", tags=["realtime"])


@router.get("/summary", response_model=ApiResponse)
def summary() -> ApiResponse:
    return ApiResponse(meta=build_meta({}, analytics_service.backend_mode), data=analytics_service.realtime_summary())


@router.get("/stations", response_model=ApiResponse)
def stations(region_id: str | None = None, status: str | None = None) -> ApiResponse:
    filters = {"region_id": region_id, "status": status}
    return ApiResponse(meta=build_meta(filters, analytics_service.backend_mode), data=analytics_service.realtime_stations(region_id, status))


@router.get("/alerts", response_model=ApiResponse)
def alerts(min_bikes: int = Query(default=2), min_docks: int = Query(default=2)) -> ApiResponse:
    filters = {"min_bikes": min_bikes, "min_docks": min_docks}
    return ApiResponse(meta=build_meta(filters, analytics_service.backend_mode), data=analytics_service.realtime_alerts(min_bikes, min_docks))


@router.post("/refresh", response_model=ApiResponse)
def refresh() -> ApiResponse:
    data = analytics_service.refresh_realtime()
    return ApiResponse(meta=build_meta({}, analytics_service.backend_mode), data=data)
