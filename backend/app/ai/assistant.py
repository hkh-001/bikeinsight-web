from __future__ import annotations

import json
import re
from typing import Any

from app.ai.ask_planner import plan_ask
from app.ai.builders import context_builders
from app.ai.config import llm_settings
from app.ai.tool_router import route_tools
from app.ai.tools import TOOLS
from app.ai.builders import PageContext
from app.ai.providers.base import LLMGenerationResult
from app.ai.providers.openai_compatible import OpenAICompatibleProvider
from app.api.schemas.ai import AIAskRequest, AIExplainChartRequest, AISummaryRequest
from app.api.schemas.common import FilterParams
from app.core.exceptions import AppError
from app.services.analytics_service import analytics_service


SCOPE_NOTICE = "Answers are limited to the current page context and the current filters."


class InsightAssistant:
    FOLLOW_UP_POOLS: dict[str, dict[str, list[str]]] = {
        "dashboard": {
            "summary": [
                "What stands out most on this dashboard?",
                "What is the most important anomaly in the current filter?",
            ],
            "chart": [
                "Explain the main trend on this page.",
                "What does the main chart show right now?",
            ],
            "entity": [
                "Which station matters most on this page?",
                "Which hotspot matters most in the current filter?",
            ],
            "anomaly": [
                "What is the most important anomaly in the current filter?",
                "What deserves the most attention on this page?",
            ],
        },
        "timeseries": {
            "summary": [
                "What stands out most in this time series?",
                "What changed most in the current window?",
            ],
            "chart": [
                "Explain the main trend here.",
                "What does the main chart show in the current filter?",
            ],
            "entity": [
                "Which hour stands out most in the current filter?",
                "Which point matters most on this page?",
            ],
            "anomaly": [
                "What is the most important anomaly in the current filter?",
                "What changed most in the current window?",
            ],
        },
        "realtime": {
            "summary": [
                "What stands out most right now?",
                "What is the most important anomaly in the current filter?",
            ],
            "chart": [
                "Explain the main realtime chart.",
                "What does the main realtime map show right now?",
            ],
            "entity": [
                "Which station matters most right now?",
                "Which alert station matters most right now?",
            ],
            "anomaly": [
                "What is the most important anomaly in the current filter?",
                "Which station needs attention right now?",
            ],
        },
        "station": {
            "summary": [
                "What stands out most about this station?",
                "What should I pay attention to for this station?",
            ],
            "chart": [
                "What is the most important trend for this station?",
                "Explain the main trend for this station.",
            ],
            "entity": [
                "Is this station mostly outbound or inbound?",
                "What defines this station profile?",
            ],
            "anomaly": [
                "Is this station behaving unusually?",
                "What is the main anomaly for this station?",
            ],
        },
        "spatial": {
            "summary": [
                "What stands out most in the current spatial distribution?",
                "What is the most important thing on the map right now?",
            ],
            "chart": [
                "Explain the main spatial pattern on this page.",
                "Is activity concentrated or spread out right now?",
            ],
            "entity": [
                "Which region deserves the most attention?",
                "Which stations are the main hotspots in the current filter?",
            ],
            "anomaly": [
                "Is there an unusual spatial pattern in the current filter?",
                "What hotspot matters most right now?",
            ],
        },
        "od": {
            "summary": [
                "What is the most important flow pattern on this page?",
                "What is the main structural takeaway from this page?",
            ],
            "chart": [
                "Explain the main OD flow pattern on this page.",
                "What does the primary OD flow show right now?",
            ],
            "entity": [
                "Which corridor deserves the most attention?",
                "What is the strongest OD relationship in the current filter?",
            ],
            "anomaly": [
                "What is the most important anomaly in the current OD view?",
                "What should I pay attention to in the current OD structure?",
            ],
        },
    }

    def _limit_list(self, value: Any, limit: int) -> list[Any]:
        if not isinstance(value, list):
            return []
        return value[:limit]

    def _normalize_question(self, question: str) -> str:
        return re.sub(r"[^a-z0-9\s]+", " ", question.lower()).strip()

    def _build_page_metrics(
        self, page: str, filters: FilterParams, frontend_context: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if isinstance(frontend_context, dict):
            metrics = frontend_context.get("pageMetrics")
            if isinstance(metrics, dict):
                return {
                    "total_rides": metrics.get("total_rides"),
                    "active_station_count": metrics.get("active_station_count"),
                    "peak_hour": metrics.get("peak_hour"),
                    "current_window": metrics.get("current_window"),
                    "previous_window": metrics.get("previous_window"),
                    "change_rate": metrics.get("change_rate"),
                    "snapshot_time": metrics.get("snapshot_time"),
                    "alert_station_count": metrics.get("alert_station_count"),
                    "realtime_source": metrics.get("realtime_source"),
                    "station_name": metrics.get("station_name"),
                    "depart_count": metrics.get("depart_count"),
                    "arrive_count": metrics.get("arrive_count"),
                    "net_outflow": metrics.get("net_outflow"),
                    "station_count": metrics.get("station_count"),
                    "region_count": metrics.get("region_count"),
                    "hotspot_count": metrics.get("hotspot_count"),
                    "flow_count": metrics.get("flow_count"),
                    "corridor_count": metrics.get("corridor_count"),
                    "matrix_pair_count": metrics.get("matrix_pair_count"),
                }

        if page == "dashboard":
            summary = analytics_service.overview_summary(filters)
            return {
                "total_rides": summary.get("total_rides"),
                "active_station_count": summary.get("active_station_count"),
                "peak_hour": summary.get("peak_hour"),
            }
        if page == "timeseries":
            compare = analytics_service.compare_windows(filters)
            return {
                "current_window": compare.get("current"),
                "previous_window": compare.get("previous"),
                "change_rate": compare.get("change_rate"),
            }
        if page == "realtime":
            summary = analytics_service.realtime_summary()
            return {
                "snapshot_time": summary.get("snapshot_time"),
                "alert_station_count": summary.get("alert_station_count"),
                "realtime_source": summary.get("realtime_source"),
            }
        if page == "station":
            return {
                "station_name": None,
                "depart_count": None,
                "arrive_count": None,
                "net_outflow": None,
                "peak_hour": None,
            }
        if page == "spatial":
            station_points = analytics_service.station_points(filters)
            regions = analytics_service.regions()
            heatmap = analytics_service.heatmap(filters)
            return {
                "station_count": len(station_points),
                "region_count": len(regions),
                "hotspot_count": sum(1 for item in heatmap if (item.get("intensity", 0) or 0) > 0),
            }
        if page == "od":
            flows = analytics_service.od_flows(filters)
            corridors = analytics_service.corridors(filters)
            matrix = analytics_service.od_matrix(filters)
            links = matrix.get("links", []) if isinstance(matrix, dict) else []
            return {
                "flow_count": len(flows),
                "corridor_count": len(corridors),
                "matrix_pair_count": len(links),
            }
        return {}

    def _build_base_context_pool(self, payload: AIAskRequest, server_context: PageContext, filters: FilterParams) -> dict[str, Any]:
        frontend_context = payload.context_payload if isinstance(payload.context_payload, dict) else {}

        page_summary = self._limit_list(frontend_context.get("pageSummary"), 3) or server_context.page_summary[:3]
        chart_summaries = self._limit_list(frontend_context.get("chartSummaries"), 2) or server_context.chart_summaries[:2]
        priority_entities = self._limit_list(frontend_context.get("priorityEntities"), 4) or server_context.priority_entities[:4]
        page_metrics = self._build_page_metrics(payload.page, filters, frontend_context)
        selected_entity = frontend_context.get("selectedEntity") if isinstance(frontend_context.get("selectedEntity"), dict) else {}

        primary_chart = chart_summaries[0] if chart_summaries else (server_context.chart_summaries[0] if server_context.chart_summaries else {})
        secondary_charts = chart_summaries[1:2]

        return {
            "page": payload.page,
            "filters": filters.model_dump(mode="json"),
            "page_summary": page_summary,
            "primary_chart": primary_chart,
            "secondary_charts": secondary_charts,
            "priority_entities": priority_entities,
            "visible_widgets": payload.visible_widgets,
            "page_metrics": page_metrics,
            "selected_entity": selected_entity,
        }

    def _select_context(self, base_context_pool: dict[str, Any], page: str, question: str, intent: str) -> dict[str, Any]:
        plan = plan_ask(page, question, intent)
        lowered = " ".join(question.strip().lower().split())
        selected_context: dict[str, Any] = {
            "page": base_context_pool["page"],
            "task_type": plan.task_type,
        }
        for slot in plan.context_slots:
            if slot == "page_metrics":
                metrics = base_context_pool.get("page_metrics", {})
                selected_context["page_metrics"] = {
                    key: metrics.get(key) for key in plan.page_metric_keys if key in metrics and metrics.get(key) is not None
                }
                continue
            value = base_context_pool.get(slot)
            if value:
                selected_context[slot] = value
        if (
            page == "timeseries"
            and plan.task_type == "priority_entity_focus"
            and "hour" in lowered
            and isinstance(selected_context.get("priority_entities"), list)
        ):
            hour_entities = [
                item
                for item in selected_context["priority_entities"]
                if isinstance(item, dict) and (item.get("label") == "top_hour" or item.get("start_hour") is not None)
            ]
            if hour_entities:
                selected_context["priority_entities"] = hour_entities[:4]
        if (
            page == "spatial"
            and any(token in lowered for token in ("heatmap", "bar chart", "auxiliary chart", "hotspot strength"))
            and base_context_pool.get("secondary_charts")
        ):
            selected_context["secondary_charts"] = base_context_pool.get("secondary_charts")
        if (
            page == "od"
            and any(token in lowered for token in ("matrix", "table", "auxiliary chart", "matrix link"))
            and base_context_pool.get("secondary_charts")
        ):
            selected_context["secondary_charts"] = base_context_pool.get("secondary_charts")
        return selected_context

    def _execute_tools(
        self, page: str, question: str, task_type: str, filters: FilterParams, base_context_pool: dict[str, Any]
    ) -> dict[str, Any]:
        tool_context: dict[str, Any] = {}
        selected_entity = base_context_pool.get("selected_entity") if isinstance(base_context_pool.get("selected_entity"), dict) else {}
        station_id = selected_entity.get("station_id")
        for tool_name in route_tools(page, question, task_type):
            tool_fn = TOOLS.get(tool_name)
            if not tool_fn:
                continue
            if tool_name == "get_station_profile_summary":
                tool_context[tool_name] = tool_fn(filters, station_id=station_id)
            else:
                tool_context[tool_name] = tool_fn(filters)
            if len(tool_context) >= 2:
                break
        return tool_context

    def _route_ask_intent(self, question: str) -> str:
        lowered = re.sub(r"\s+", " ", question.strip().lower())

        out_of_scope_tokens = [
            "sql",
            "database",
            "query raw data",
            "query the database",
            "another station",
            "other station",
            "compare this station",
            "another region",
            "other region",
            "compare region",
            "another corridor",
            "other corridor",
            "compare corridor",
            "another page",
            "other pages",
            "compare across pages",
            "all pages",
            "system-wide",
            "cross-page",
        ]
        if any(token in lowered for token in out_of_scope_tokens):
            return "out_of_scope"

        chart_tokens = [
            "explain the main trend",
            "explain the main chart",
            "explain this chart",
            "what does this chart show",
            "interpret the trend",
            "explain the trend",
        ]
        if any(token in lowered for token in chart_tokens):
            return "chart_explain"

        entity_tokens = [
            "which station matters most",
            "what station matters most",
            "which entity matters most",
            "what matters most right now",
            "which hour stands out most",
            "which point matters most",
            "which corridor",
            "od relationship",
            "origin destination",
            "top station",
            "hotspot",
            "key entity",
        ]
        if any(token in lowered for token in entity_tokens):
            return "entity_followup"

        summary_tokens = [
            "summarize",
            "biggest trend",
            "what stands out",
            "main takeaway",
            "most important on this page",
            "biggest anomaly",
            "most important anomaly",
        ]
        if any(token in lowered for token in summary_tokens):
            return "page_summary"

        if "trend" in lowered or "chart" in lowered:
            return "chart_explain"

        return "page_summary"

    def _ask_system_prompt(self) -> str:
        return (
            "You are a controlled analytics assistant for the current page only. "
            "Use only the provided page context and current filters. "
            "If the question can be answered from the current page, answer directly and naturally. "
            "Only tighten the answer when the request clearly goes beyond the current page scope. "
            "Do not invent facts, do not use cross-page reasoning, and do not imply database access."
        )

    def _ask_user_prompt(self, intent: str, question: str, selected_context: dict[str, Any]) -> str:
        task_type = selected_context.get("task_type")
        if task_type == "compare_window_focus":
            return (
                "Answer the user's question by prioritizing the compare-window metrics, any compare-window tool summary, and the main chart. "
                "Explain what changed most in the current window under the current filters in a concise analytical tone.\n"
                f"Question: {question}\n"
                f"Context:\n{json.dumps(selected_context, ensure_ascii=False)}"
            )
        if task_type == "realtime_snapshot_focus":
            return (
                "Answer the user's question by prioritizing the realtime snapshot metrics, any realtime alert tool summary, current page summary, and priority entities. "
                "State what matters most right now under the current snapshot.\n"
                f"Question: {question}\n"
                f"Context:\n{json.dumps(selected_context, ensure_ascii=False)}"
            )
        if task_type == "trend_interpretation" or intent == "chart_explain":
            return (
                "Answer the user's question by prioritizing the primary chart context. "
                "Explain the main trend in a concise analytical tone, and include up to 2 concrete observations.\n"
                f"Question: {question}\n"
                f"Context:\n{json.dumps(selected_context, ensure_ascii=False)}"
            )
        if task_type == "priority_entity_focus" or intent == "entity_followup":
            return (
                "Answer by prioritizing the priority entities for the current page. "
                "Identify which entity matters most right now and briefly explain why based on the current page context.\n"
                f"Question: {question}\n"
                f"Context:\n{json.dumps(selected_context, ensure_ascii=False)}"
            )
        if task_type == "anomaly_focus":
            return (
                "Answer by prioritizing the strongest anomaly or standout issue visible in the selected page context. "
                "Use the current page metrics, primary chart, priority entities, and any tool summaries when available, and keep the answer concise.\n"
                f"Question: {question}\n"
                f"Context:\n{json.dumps(selected_context, ensure_ascii=False)}"
            )
        if intent == "out_of_scope":
            return (
                "The user is asking beyond the current page scope. "
                "Give one short boundary sentence, then offer one current-page direction you can still help with.\n"
                f"Question: {question}\n"
                f"Context:\n{json.dumps(selected_context, ensure_ascii=False)}"
            )
        return (
            "Answer the user's question using the current page summary first. "
            "Use only the selected current-page context, and focus on the biggest trend, standout point, anomaly, or takeaway on this page. "
            "Keep the answer under 120 words.\n"
            f"Question: {question}\n"
            f"Context:\n{json.dumps(selected_context, ensure_ascii=False)}"
        )

    def _ask_fallback_text(self, intent: str, selected_context: dict[str, Any]) -> str:
        task_type = str(selected_context.get("task_type", ""))
        page_summary = selected_context.get("page_summary", [])
        primary_chart = selected_context.get("primary_chart") if isinstance(selected_context.get("primary_chart"), dict) else {}
        priority_entities = selected_context.get("priority_entities", [])
        page_metrics = selected_context.get("page_metrics") if isinstance(selected_context.get("page_metrics"), dict) else {}
        tool_context = selected_context.get("tool_context") if isinstance(selected_context.get("tool_context"), dict) else {}

        compare_window_tool = tool_context.get("get_compare_window") if isinstance(tool_context.get("get_compare_window"), dict) else {}
        realtime_alerts_tool = tool_context.get("get_realtime_alerts") if isinstance(tool_context.get("get_realtime_alerts"), dict) else {}
        dashboard_hotspots_tool = (
            tool_context.get("get_dashboard_hotspots_summary")
            if isinstance(tool_context.get("get_dashboard_hotspots_summary"), dict)
            else {}
        )
        spatial_distribution_tool = (
            tool_context.get("get_spatial_distribution_summary")
            if isinstance(tool_context.get("get_spatial_distribution_summary"), dict)
            else {}
        )
        od_corridor_tool = (
            tool_context.get("get_od_corridor_summary")
            if isinstance(tool_context.get("get_od_corridor_summary"), dict)
            else {}
        )
        station_profile_tool = (
            tool_context.get("get_station_profile_summary")
            if isinstance(tool_context.get("get_station_profile_summary"), dict)
            else {}
        )

        if task_type == "compare_window_focus" and page_metrics:
            if compare_window_tool.get("summary"):
                return str(compare_window_tool["summary"])
            current = page_metrics.get("current_window", "--")
            previous = page_metrics.get("previous_window", "--")
            change_rate = page_metrics.get("change_rate", "--")
            return (
                f"Based on the current page context, the biggest change is in the current window: "
                f"{current} versus {previous}, with change rate {change_rate}."
            )

        if task_type == "realtime_snapshot_focus" and page_metrics:
            if realtime_alerts_tool.get("summary"):
                return str(realtime_alerts_tool["summary"])
            snapshot_time = page_metrics.get("snapshot_time", "--")
            alert_count = page_metrics.get("alert_station_count", "--")
            source = page_metrics.get("realtime_source", "unknown")
            return (
                f"Based on the current realtime snapshot at {snapshot_time}, "
                f"the standout signal is {alert_count} alert stations from source {source}."
            )

        if task_type == "trend_interpretation":
            if od_corridor_tool.get("summary"):
                return str(od_corridor_tool["summary"])
            if spatial_distribution_tool.get("summary"):
                return str(spatial_distribution_tool["summary"])
            return str(
                primary_chart.get("summary")
                or "Based on the current page, the main chart shows the strongest trend under the current filters."
            )

        if task_type == "anomaly_focus":
            if realtime_alerts_tool.get("summary"):
                return str(realtime_alerts_tool["summary"])
            if dashboard_hotspots_tool.get("summary"):
                return str(dashboard_hotspots_tool["summary"])
            if spatial_distribution_tool.get("summary"):
                return str(spatial_distribution_tool["summary"])
            if od_corridor_tool.get("summary"):
                return str(od_corridor_tool["summary"])
            if station_profile_tool.get("summary"):
                return str(station_profile_tool["summary"])
            if priority_entities:
                first_entity = priority_entities[0]
                entity_name = (
                    first_entity.get("station_name")
                    or first_entity.get("label")
                    or first_entity.get("corridor")
                    or "the current top entity"
                )
                return f"Based on the current page context, the main anomaly is concentrated around {entity_name}."
            if page_summary:
                return " ".join(str(item) for item in page_summary[:2])

        if intent == "chart_explain":
            return str(
                primary_chart.get("summary")
                or "Based on the current page, the main chart shows the strongest trend under the current filters."
            )

        if task_type == "priority_entity_focus" or intent == "entity_followup":
            if realtime_alerts_tool.get("summary"):
                top_items = realtime_alerts_tool.get("top_items", [])
                if top_items:
                    station_name = top_items[0].get("station_name")
                    if station_name:
                        return f"Based on the current realtime alerts, {station_name} matters most right now because it is at the top of the current alert list."
            if dashboard_hotspots_tool.get("summary"):
                top_items = dashboard_hotspots_tool.get("top_items", [])
                if top_items:
                    station_name = top_items[0].get("station_name")
                    ride_count = top_items[0].get("ride_count")
                    if station_name:
                        return f"Based on the current dashboard hotspots, {station_name} matters most right now with {ride_count} rides in the current filter."
            if spatial_distribution_tool.get("summary"):
                top_items = spatial_distribution_tool.get("top_items", [])
                if top_items:
                    station_name = top_items[0].get("station_name")
                    intensity = top_items[0].get("intensity")
                    if station_name:
                        return (
                            f"Based on the current spatial hotspot summary, {station_name} matters most right now "
                            f"with intensity {intensity} in the active filter."
                        )
            if od_corridor_tool.get("summary"):
                top_items = od_corridor_tool.get("top_items", [])
                highlights = od_corridor_tool.get("highlights", [])
                if top_items:
                    corridor = top_items[0].get("corridor")
                    flow_count = top_items[0].get("flow_count")
                    if corridor:
                        return (
                            f"Based on the current OD corridor summary, {corridor} matters most right now "
                            f"with flow count {flow_count} in the active filter."
                        )
                if highlights:
                    strongest = highlights[0].get("strongest_od_relationship")
                    value = highlights[0].get("value")
                    if strongest:
                        return (
                            f"Based on the current OD summary, the strongest visible relationship is {strongest} "
                            f"with value {value} in the active filter."
                        )
            if station_profile_tool.get("summary"):
                top_items = station_profile_tool.get("top_items", [])
                if top_items:
                    station_name = top_items[0].get("station_name")
                    direction = top_items[0].get("direction")
                    if station_name:
                        return f"Based on the current station profile, {station_name} is behaving mainly as a {direction} station under the current filter."
            if priority_entities:
                top_entity = priority_entities[0]
                if top_entity.get("start_hour") is not None:
                    entity_name = f"hour {top_entity.get('start_hour')}"
                else:
                    entity_name = (
                        top_entity.get("station_name")
                        or top_entity.get("corridor")
                        or top_entity.get("label")
                        or "the top current entity"
                    )
                return f"Based on the current page context, {entity_name} matters most right now because it appears as a top-priority entity under the current filters."
            return "Based on the current page context, the most important entity is the one highlighted in the current priority list."

        if intent == "out_of_scope":
            return (
                "I can only answer from the current page context and current filters. "
                "I can still summarize the main trend here or explain the primary chart on this page."
            )

        if task_type == "summary_synthesis":
            if station_profile_tool.get("summary"):
                return str(station_profile_tool["summary"])
            tool_summaries = [
                str(summary)
                for summary in (
                    dashboard_hotspots_tool.get("summary"),
                    realtime_alerts_tool.get("summary"),
                    compare_window_tool.get("summary"),
                    station_profile_tool.get("summary"),
                    spatial_distribution_tool.get("summary"),
                    od_corridor_tool.get("summary"),
                )
                if summary
            ]
            if tool_summaries and page_summary:
                return f"{page_summary[0]} {tool_summaries[0]}"
            if tool_summaries:
                return tool_summaries[0]

        if page_summary:
            return " ".join(str(item) for item in page_summary[:2])
        return "Based on the current page context, the main takeaway is in the current page summary and highlighted entities."

    def _build_follow_ups(self, page: str, intent: str, question: str) -> list[str]:
        pools = self.FOLLOW_UP_POOLS.get(page, {})
        order_by_intent = {
            "page_summary": ["chart", "entity", "anomaly", "summary"],
            "chart_explain": ["entity", "summary", "anomaly", "chart"],
            "entity_followup": ["summary", "chart", "anomaly", "entity"],
            "out_of_scope": ["summary", "chart", "entity", "anomaly"],
        }
        order = order_by_intent.get(intent, ["summary", "chart", "entity", "anomaly"])
        normalized_question = self._normalize_question(question)
        follow_ups: list[str] = []
        seen: set[str] = set()

        for category in order:
            for candidate in pools.get(category, []):
                normalized_candidate = self._normalize_question(candidate)
                if not normalized_candidate or normalized_candidate in seen:
                    continue
                if normalized_candidate == normalized_question:
                    continue
                if normalized_question and (
                    normalized_candidate in normalized_question or normalized_question in normalized_candidate
                ):
                    continue
                seen.add(normalized_candidate)
                follow_ups.append(candidate)
                if len(follow_ups) == 3:
                    return follow_ups

        fallback_pool = [
            "Summarize the biggest trend on this page",
            "Explain the main chart on this page",
            "Point out the most important anomaly in the current filter",
        ]
        for candidate in fallback_pool:
            normalized_candidate = self._normalize_question(candidate)
            if normalized_candidate in seen or normalized_candidate == normalized_question:
                continue
            seen.add(normalized_candidate)
            follow_ups.append(candidate)
            if len(follow_ups) == 3:
                break
        return follow_ups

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
        server_context = self._build_context(payload.page, filters)
        base_context_pool = self._build_base_context_pool(payload, server_context, filters)
        intent = self._route_ask_intent(payload.question)
        selected_context = self._select_context(base_context_pool, payload.page, payload.question, intent)
        selected_context["tool_context"] = self._execute_tools(
            payload.page,
            payload.question,
            str(selected_context.get("task_type", "")),
            filters,
            base_context_pool,
        )
        generation = self._run_llm(
            system_prompt=self._ask_system_prompt(),
            user_prompt=self._ask_user_prompt(intent, payload.question, selected_context),
        )
        fallback_text = self._ask_fallback_text(intent, selected_context)
        response = self._base_response(payload.page, filters, generation)
        response.update(
            {
                "answer": generation.text or fallback_text,
                "citations": selected_context.get("priority_entities", [])[:5],
                "follow_ups": self._build_follow_ups(payload.page, intent, payload.question),
                "intent": intent,
            }
        )
        return response


assistant = InsightAssistant()
