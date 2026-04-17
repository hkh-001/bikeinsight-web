from __future__ import annotations

from fastapi import APIRouter

from app.api.schemas.common import ApiResponse
from app.services.analytics_service import analytics_service
from app.utils.filters import build_meta

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/data-coverage", response_model=ApiResponse)
def data_coverage() -> ApiResponse:
    return ApiResponse(meta=build_meta({}, analytics_service.backend_mode), data=analytics_service.data_coverage())
