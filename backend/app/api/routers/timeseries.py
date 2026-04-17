from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query

from app.api.schemas.common import ApiResponse, FilterParams, TimeGranularity
from app.services.analytics_service import analytics_service
from app.utils.filters import build_meta

router = APIRouter(prefix="/api/timeseries", tags=["timeseries"])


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


@router.get("/rides", response_model=ApiResponse)
def rides(filters: FilterParams = Depends(parse_filters)) -> ApiResponse:
    return ApiResponse(meta=build_meta(filters, analytics_service.backend_mode), data=analytics_service.rides_series(filters))


@router.get("/peak-pattern", response_model=ApiResponse)
def peak_pattern(filters: FilterParams = Depends(parse_filters)) -> ApiResponse:
    return ApiResponse(meta=build_meta(filters, analytics_service.backend_mode), data=analytics_service.peak_pattern(filters))


@router.get("/compare", response_model=ApiResponse)
def compare(filters: FilterParams = Depends(parse_filters)) -> ApiResponse:
    return ApiResponse(meta=build_meta(filters, analytics_service.backend_mode), data=analytics_service.compare_windows(filters))
