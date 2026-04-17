from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query

from app.api.schemas.common import ApiResponse, FilterParams, TimeGranularity
from app.services.analytics_service import analytics_service
from app.utils.filters import build_meta

router = APIRouter(prefix="/api/overview", tags=["overview"])


def make_filters(
    start_date: date | None = None,
    end_date: date | None = None,
    time_granularity: TimeGranularity = "day",
    region_ids: list[str] = Query(default=[]),
    station_ids: list[str] = Query(default=[]),
    user_type: str | None = None,
    bike_type: str | None = None,
    top_n: int = 10,
) -> FilterParams:
    return FilterParams(
        start_date=start_date,
        end_date=end_date,
        time_granularity=time_granularity,
        region_ids=region_ids,
        station_ids=station_ids,
        user_type=user_type,
        bike_type=bike_type,
        top_n=top_n,
    )


@router.get("/summary", response_model=ApiResponse)
def summary(filters: FilterParams = Depends(make_filters)) -> ApiResponse:
    return ApiResponse(meta=build_meta(filters, analytics_service.backend_mode), data=analytics_service.overview_summary(filters))


@router.get("/kpis-trend", response_model=ApiResponse)
def kpis_trend(filters: FilterParams = Depends(make_filters)) -> ApiResponse:
    return ApiResponse(meta=build_meta(filters, analytics_service.backend_mode), data=analytics_service.kpi_trend(filters))


@router.get("/hotspots", response_model=ApiResponse)
def hotspots(filters: FilterParams = Depends(make_filters)) -> ApiResponse:
    return ApiResponse(meta=build_meta(filters, analytics_service.backend_mode), data=analytics_service.hotspots(filters))
