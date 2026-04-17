from fastapi import APIRouter

from app.ai.assistant import assistant
from app.api.schemas.ai import AIAskRequest, AIExplainChartRequest, AISummaryRequest
from app.api.schemas.common import ApiResponse
from app.services.analytics_service import analytics_service
from app.utils.filters import build_meta

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/ask", response_model=ApiResponse)
def ask(payload: AIAskRequest) -> ApiResponse:
    return ApiResponse(meta=build_meta(payload.filters, analytics_service.backend_mode), data=assistant.ask(payload))


@router.post("/summary", response_model=ApiResponse)
def summary(payload: AISummaryRequest) -> ApiResponse:
    return ApiResponse(meta=build_meta(payload.filters, analytics_service.backend_mode), data=assistant.summarize(payload))


@router.post("/explain-chart", response_model=ApiResponse)
def explain_chart(payload: AIExplainChartRequest) -> ApiResponse:
    return ApiResponse(meta=build_meta(payload.filters, analytics_service.backend_mode), data=assistant.explain_chart(payload))
