from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query

from app.api.schemas.common import ApiResponse, FilterParams, TimeGranularity
from app.services.analytics_service import analytics_service
from app.utils.filters import build_meta

router = APIRouter(prefix="/api/station", tags=["station"])


def parse_filters(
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


@router.get("/profile/{station_id}", response_model=ApiResponse)
def profile(station_id: str, filters: FilterParams = Depends(parse_filters)) -> ApiResponse:
    return ApiResponse(meta=build_meta(filters, analytics_service.backend_mode), data=analytics_service.station_profile(station_id, filters))


@router.get("/ranking", response_model=ApiResponse)
def ranking(metric: str = "ride_count", filters: FilterParams = Depends(parse_filters)) -> ApiResponse:
    return ApiResponse(meta=build_meta(filters, analytics_service.backend_mode), data=analytics_service.station_ranking(filters, metric))


@router.get("/daily-profile", response_model=ApiResponse)
def daily_profile(station_id: str, filters: FilterParams = Depends(parse_filters)) -> ApiResponse:
    return ApiResponse(meta=build_meta(filters, analytics_service.backend_mode), data=analytics_service.station_daily_profile(station_id, filters))
