from __future__ import annotations

import json
from typing import Any

from app.ai.builders import context_builders
from app.ai.config import llm_settings
from app.ai.providers.base import LLMGenerationResult
from app.ai.providers.openai_compatible import OpenAICompatibleProvider
from app.api.schemas.ai import AIAskRequest, AIExplainChartRequest, AISummaryRequest
from app.api.schemas.common import FilterParams
from app.core.exceptions import AppError


SCOPE_NOTICE = "Answers are limited to the current page context and the current filters."


class InsightAssistant:
    def _build_context(self, page: str, filters: FilterParams):
        try:
            return context_builders.build(page, filters)
        except ValueError as exc:
            raise AppError(400, "AI_PAGE_UNSUPPORTED", str(exc)) from exc

    def _run_llm(self, system_prompt: str, user_prompt: str) -> LLMGenerationResult:
        if not llm_settings.enabled:
            return LLMGenerationResult(
                text="",
                source="fallback",
                model_name="fallback",
                fallback_in_use=True,
            )
        provider = OpenAICompatibleProvider()
        return provider.generate(system_prompt, user_prompt)

    def _base_response(self, page: str, filters: FilterParams, generation: LLMGenerationResult) -> dict[str, Any]:
        return {
            "page": page,
            "filters": filters.model_dump(mode="json"),
            "scope_notice": SCOPE_NOTICE,
            "source": generation.source,
            "model_name": generation.model_name,
            "fallback_in_use": generation.fallback_in_use,
        }

    def summarize(self, payload: AISummaryRequest) -> dict:
        filters = FilterParams(**payload.filters)
        context = self._build_context(payload.page, filters)
        generation = self._run_llm(
            system_prompt="You are a careful transportation analytics assistant. Use only the provided page context. Do not invent missing facts.",
            user_prompt=(
                "Give 3 short bullets only: main trend, main anomaly, and one actionable conclusion. Keep the answer under 120 words.\n"
                f"Context:\n{json.dumps(context.to_prompt_payload(), ensure_ascii=False)}"
            ),
        )
        fallback_summary = " ".join(context.page_summary[:3])
        response = self._base_response(payload.page, filters, generation)
        response.update(
            {
                "summary": generation.text or fallback_summary,
                "key_findings": context.priority_entities[:5],
                "risks": [
                    "This answer is restricted to the current page context.",
                    "No direct database access or free-form SQL is allowed in this mode.",
                ],
            }
        )
        return response

    def explain_chart(self, payload: AIExplainChartRequest) -> dict:
        filters = FilterParams(**payload.filters)
        context = self._build_context(payload.page, filters)
        requested_summary = {
            "chart_id": payload.chart_id,
            "chart_title": payload.chart_title,
            "chart_type": payload.chart_type,
            "chart_payload": payload.chart_payload,
        }
        generation = self._run_llm(
            system_prompt="You explain charts conservatively. Use only the provided chart summary and page context.",
            user_prompt=(
                "In under 100 words, explain the chart, list up to 2 highlights, and mention at most 1 anomaly.\n"
                f"Page context:\n{json.dumps(context.to_prompt_payload(), ensure_ascii=False)}\n"
                f"Chart:\n{json.dumps(requested_summary, ensure_ascii=False)}"
            ),
        )
        fallback_text = f"{payload.chart_title} shows the main pattern for the current {payload.page} page. Focus on the highlighted points and compare them with the current filter context."
        response = self._base_response(payload.page, filters, generation)
        response.update(
            {
                "explanation": generation.text or fallback_text,
                "highlights": payload.chart_payload.get("highlights", [])[:3],
                "anomalies": payload.chart_payload.get("anomalies", [])[:3],
            }
        )
        return response

    def ask(self, payload: AIAskRequest) -> dict:
        filters = FilterParams(**payload.filters)
        context = self._build_context(payload.page, filters)
        generation = self._run_llm(
            system_prompt="You answer only within the current page context and current filters. If the user asks beyond that scope, say so clearly.",
            user_prompt=(
                f"Question: {payload.question}\n"
                f"Visible widgets: {payload.visible_widgets}\n"
                f"Page context:\n{json.dumps(context.to_prompt_payload(), ensure_ascii=False)}"
            ),
        )
        fallback_text = "I can answer questions about the current page only. Based on the current context, focus on the highlighted trends, priority entities, and current filter scope."
        response = self._base_response(payload.page, filters, generation)
        response.update(
            {
                "answer": generation.text or fallback_text,
                "citations": context.priority_entities[:5],
                "follow_ups": [
                    "Summarize the biggest trend on this page",
                    "Explain the main chart on this page",
                    "Point out the most important anomaly in the current filter",
                ],
            }
        )
        return response


assistant = InsightAssistant()
