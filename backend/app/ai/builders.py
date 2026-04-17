from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.api.schemas.common import FilterParams
from app.services.analytics_service import analytics_service


def _trim_text(text: str, limit: int = 180) -> str:
    clean = " ".join(str(text).split())
    return clean if len(clean) <= limit else clean[: limit - 3].rstrip() + "..."


def _limit_items(items: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    return items[:limit]


@dataclass
class PageContext:
    page: str
    page_summary: list[str]
    chart_summaries: list[dict[str, Any]]
    priority_entities: list[dict[str, Any]]

    def to_prompt_payload(self) -> dict[str, Any]:
        return {
            "page": self.page,
            "page_summary": self.page_summary[:3],
            "chart_summaries": self.chart_summaries[:2],
            "priority_entities": self.priority_entities[:4],
        }


class DashboardContextBuilder:
    page = "dashboard"

    def build(self, filters: FilterParams) -> PageContext:
        summary = analytics_service.overview_summary(filters)
        trend = analytics_service.kpi_trend(filters)
        hotspots = analytics_service.hotspots(filters)
        latest_trend = trend[-1] if trend else {}
        peak_trend = max(trend, key=lambda item: item.get("ride_count", 0)) if trend else {}
        page_summary = [
            _trim_text(
                f"Total rides {summary.get('total_rides', 0)}; active stations {summary.get('active_station_count', 0)}."
            ),
            _trim_text(
                f"Average duration {summary.get('avg_duration_sec', 0)} seconds; peak hour {summary.get('peak_hour', 'N/A')}."
            ),
            _trim_text(
                f"Latest trend point {latest_trend.get('ride_count', 0)} rides; peak point {peak_trend.get('ride_count', 0)} rides."
            ),
        ]
        chart_summaries = [
            {
                "chart_id": "ride_trend",
                "chart_title": "Ride Trend",
                "chart_type": "line",
                "summary": _trim_text(
                    f"Trend has {len(trend)} points; latest {latest_trend.get('ride_count', 0)} rides; peak {peak_trend.get('ride_count', 0)} rides.",
                    140,
                ),
                "highlights": _limit_items(trend[-2:] if len(trend) >= 2 else trend, 2),
            },
            {
                "chart_id": "hotspot_stations",
                "chart_title": "Hotspot Stations",
                "chart_type": "map",
                "summary": _trim_text(
                    f"Top hotspot is {hotspots[0]['station_name']}" if hotspots else "No hotspot stations in the current filter.",
                    140,
                ),
                "highlights": _limit_items(hotspots, 2),
            },
        ]
        priority_entities = [
            {
                "station_name": item.get("station_name"),
                "ride_count": item.get("ride_count"),
                "region_name": item.get("region_name"),
            }
            for item in hotspots[:3]
        ]
        return PageContext(
            page=self.page,
            page_summary=page_summary,
            chart_summaries=chart_summaries,
            priority_entities=priority_entities,
        )


class TimeseriesContextBuilder:
    page = "timeseries"

    def build(self, filters: FilterParams) -> PageContext:
        series = analytics_service.rides_series(filters)
        peak_pattern = analytics_service.peak_pattern(filters)
        compare = analytics_service.compare_windows(filters)
        latest = series[-1] if series else {}
        peak_point = max(series, key=lambda item: item.get("ride_count", 0)) if series else {}
        top_hours = sorted(peak_pattern, key=lambda item: item.get("ride_count", 0), reverse=True)[:2]
        page_summary = [
            _trim_text(
                f"Current window rides {compare.get('current', 0)} versus previous {compare.get('previous', 0)}."
            ),
            _trim_text(
                f"Change rate {compare.get('change_rate', 0)}; latest ride volume {latest.get('ride_count', 0)}."
            ),
            _trim_text(
                f"Strongest ride point {peak_point.get('ride_count', 0)} at {peak_point.get('start_time', 'N/A')}."
            ),
        ]
        chart_summaries = [
            {
                "chart_id": "ride_volume",
                "chart_title": "Ride Volume",
                "chart_type": "line",
                "summary": _trim_text(
                    f"Time series has {len(series)} points; peak {peak_point.get('ride_count', 0)} rides.",
                    140,
                ),
                "highlights": _limit_items(series[-2:] if len(series) >= 2 else series, 2),
            },
            {
                "chart_id": "peak_pattern",
                "chart_title": "Peak Pattern by Hour",
                "chart_type": "bar",
                "summary": _trim_text(
                    f"Top hours are {', '.join(str(item.get('start_hour')) for item in top_hours)}.",
                    140,
                )
                if top_hours
                else "No peak pattern data available.",
                "highlights": _limit_items(top_hours, 2),
            },
        ]
        priority_entities = [
            {
                "label": "latest_point",
                "start_time": latest.get("start_time"),
                "ride_count": latest.get("ride_count"),
            },
            {
                "label": "peak_point",
                "start_time": peak_point.get("start_time"),
                "ride_count": peak_point.get("ride_count"),
            },
            {
                "label": "window_compare",
                "current": compare.get("current"),
                "previous": compare.get("previous"),
                "change_rate": compare.get("change_rate"),
            },
        ] + [
            {"label": "top_hour", "start_hour": hour.get("start_hour"), "ride_count": hour.get("ride_count")}
            for hour in top_hours
        ]
        return PageContext(
            page=self.page,
            page_summary=page_summary,
            chart_summaries=chart_summaries,
            priority_entities=_limit_items(priority_entities, 4),
        )


class RealtimeContextBuilder:
    page = "realtime"

    def build(self, filters: FilterParams) -> PageContext:
        summary = analytics_service.realtime_summary()
        alerts = analytics_service.realtime_alerts(2, 2)
        stations = analytics_service.realtime_stations(None, None)
        priority_stations = stations[:3]
        page_summary = [
            _trim_text(
                f"Snapshot {summary.get('snapshot_time', 'N/A')}; source {summary.get('realtime_source', 'unknown')}."
            ),
            _trim_text(
                f"Online stations {summary.get('online_station_count', 0)}; alert stations {summary.get('alert_station_count', 0)}."
            ),
            _trim_text(
                f"Available bikes {summary.get('total_available_bikes', 0)}; available docks {summary.get('total_available_docks', 0)}."
            ),
        ]
        chart_summaries = [
            {
                "chart_id": "realtime_station_status",
                "chart_title": "Realtime Station Status",
                "chart_type": "map",
                "summary": _trim_text(
                    f"Realtime map emphasizes {len(priority_stations)} priority stations and {len(alerts)} alerts.",
                    140,
                ),
                "highlights": _limit_items(priority_stations, 2),
            }
        ]
        compact_entities = [
            {
                "station_name": item.get("station_name"),
                "status": item.get("status"),
                "available_bikes": item.get("available_bikes"),
                "available_docks": item.get("available_docks"),
                "region_name": item.get("region_name"),
            }
            for item in (alerts if alerts else priority_stations)[:4]
        ]
        return PageContext(
            page=self.page,
            page_summary=page_summary,
            chart_summaries=chart_summaries,
            priority_entities=compact_entities,
        )


class ContextBuilderRegistry:
    def __init__(self) -> None:
        self.builders = {
            "dashboard": DashboardContextBuilder(),
            "timeseries": TimeseriesContextBuilder(),
            "realtime": RealtimeContextBuilder(),
        }

    def build(self, page: str, filters: FilterParams) -> PageContext:
        builder = self.builders.get(page)
        if not builder:
            raise ValueError(f"Unsupported AI page context: {page}")
        return builder.build(filters)


context_builders = ContextBuilderRegistry()
