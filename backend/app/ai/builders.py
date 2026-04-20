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


class SpatialContextBuilder:
    page = "spatial"

    def build(self, filters: FilterParams) -> PageContext:
        station_points = analytics_service.station_points(filters)
        heatmap = analytics_service.heatmap(filters)
        regions = analytics_service.regions()

        top_hotspots = sorted(heatmap, key=lambda item: item.get("intensity", 0), reverse=True)[:3]
        top_region = max(regions, key=lambda item: item.get("station_count", 0)) if regions else {}
        hotspot_count = sum(1 for item in heatmap if (item.get("intensity", 0) or 0) > 0)

        page_summary = [
            _trim_text(
                f"Current spatial view covers {len(station_points)} stations across {len(regions)} regions under the active filter."
            ),
            _trim_text(
                f"Broadest region is {top_region.get('region_name', 'N/A')} with {top_region.get('station_count', 0)} stations."
            )
            if top_region
            else "No region overview is available in the current filter.",
            _trim_text(
                f"Top hotspot is {top_hotspots[0].get('station_name')} with intensity {top_hotspots[0].get('intensity', 0)}."
            )
            if top_hotspots
            else "No hotspot stations are visible in the current filter.",
        ]
        chart_summaries = [
            {
                "chart_id": "spatial_station_map",
                "chart_title": "Spatial Station Distribution",
                "chart_type": "map",
                "summary": _trim_text(
                    f"The primary map shows {len(station_points)} stations; top hotspot is {top_hotspots[0].get('station_name')}."
                    if top_hotspots
                    else f"The primary map shows {len(station_points)} stations in the current filter.",
                    140,
                ),
                "highlights": _limit_items(top_hotspots, 2),
            },
            {
                "chart_id": "spatial_heatmap_strength",
                "chart_title": "Spatial Hotspot Strength",
                "chart_type": "bar",
                "summary": _trim_text(
                    f"The auxiliary hotspot chart covers {len(heatmap)} stations with {hotspot_count} active hotspots.",
                    140,
                ),
                "highlights": _limit_items(top_hotspots, 2),
            },
        ]
        priority_entities = [
            {
                "station_name": item.get("station_name"),
                "intensity": item.get("intensity"),
            }
            for item in top_hotspots
        ]
        return PageContext(
            page=self.page,
            page_summary=page_summary,
            chart_summaries=chart_summaries,
            priority_entities=priority_entities,
        )


class ODContextBuilder:
    page = "od"

    def build(self, filters: FilterParams) -> PageContext:
        flows = analytics_service.od_flows(filters)
        corridors = analytics_service.corridors(filters)
        matrix = analytics_service.od_matrix(filters)
        links = matrix.get("links", []) if isinstance(matrix, dict) else []

        top_corridors = corridors[:3]
        top_corridor = top_corridors[0] if top_corridors else {}
        top_pair = links[0] if links else {}

        page_summary = [
            _trim_text(
                f"Current OD view shows {len(flows)} major flows and {len(corridors)} corridor summaries under the active filter."
            ),
            _trim_text(
                f"Strongest corridor is {top_corridor.get('corridor', 'N/A')} with flow count {top_corridor.get('flow_count', 0)}."
            )
            if top_corridor
            else "No corridor summary is available in the current filter.",
            _trim_text(
                f"Strongest OD relationship links {top_pair.get('source', 'N/A')} to {top_pair.get('target', 'N/A')} with value {top_pair.get('value', 0)}."
            )
            if top_pair
            else "No OD matrix links are available in the current filter.",
        ]
        chart_summaries = [
            {
                "chart_id": "od_main_flow",
                "chart_title": "OD Main Flow",
                "chart_type": "map",
                "summary": _trim_text(
                    f"The primary OD flow map is led by corridor {top_corridor.get('corridor')} with flow count {top_corridor.get('flow_count', 0)}."
                    if top_corridor
                    else f"The primary OD flow map covers {len(flows)} flows in the current filter.",
                    140,
                ),
                "highlights": _limit_items(top_corridors, 2),
            },
            {
                "chart_id": "od_matrix_links",
                "chart_title": "OD Matrix Links",
                "chart_type": "table",
                "summary": _trim_text(
                    f"The auxiliary OD matrix highlights {top_pair.get('source')} to {top_pair.get('target')} as the strongest visible relationship."
                    if top_pair
                    else f"The auxiliary OD matrix covers {len(links)} visible links.",
                    140,
                ),
                "highlights": _limit_items(links, 2),
            },
        ]
        priority_entities = [
            {
                "corridor": item.get("corridor"),
                "flow_count": item.get("flow_count"),
            }
            for item in top_corridors
        ]
        return PageContext(
            page=self.page,
            page_summary=page_summary,
            chart_summaries=chart_summaries,
            priority_entities=priority_entities,
        )


class StationContextBuilder:
    page = "station"

    def build(self, filters: FilterParams) -> PageContext:
        ranking = analytics_service.station_ranking(filters, "ride_count")
        if not ranking:
            return PageContext(
                page=self.page,
                page_summary=["No station profile data is available in the current filter."],
                chart_summaries=[],
                priority_entities=[],
            )

        station_id = ranking[0].get("station_id")
        profile = analytics_service.station_profile(station_id, filters) if station_id else {}
        daily_profile = analytics_service.station_daily_profile(station_id, filters) if station_id else []
        station = profile.get("station", {}) if isinstance(profile, dict) else {}

        page_summary = [
            _trim_text(f"Station {station.get('station_name', 'N/A')} in region {station.get('region_name', 'N/A')}."),
            _trim_text(
                f"Departures {profile.get('depart_count', 0)}; arrivals {profile.get('arrive_count', 0)}; net outflow {profile.get('net_outflow', 0)}."
            ),
            _trim_text(f"Peak hour {profile.get('peak_hour', 'N/A')}; daily profile has {len(daily_profile)} points."),
        ]
        chart_summaries = [
            {
                "chart_id": "station_daily_profile",
                "chart_title": "Station Daily Profile",
                "chart_type": "line",
                "summary": _trim_text(
                    f"Station daily profile has {len(daily_profile)} points; peak hour {profile.get('peak_hour', 'N/A')}.",
                    140,
                ),
                "highlights": _limit_items(daily_profile[-2:] if len(daily_profile) >= 2 else daily_profile, 2),
            }
        ]
        priority_entities = [
            {
                "station_id": station_id,
                "station_name": station.get("station_name"),
                "region_name": station.get("region_name"),
                "depart_count": profile.get("depart_count"),
                "arrive_count": profile.get("arrive_count"),
                "net_outflow": profile.get("net_outflow"),
                "peak_hour": profile.get("peak_hour"),
            }
        ]
        return PageContext(
            page=self.page,
            page_summary=page_summary,
            chart_summaries=chart_summaries,
            priority_entities=priority_entities,
        )


class ContextBuilderRegistry:
    def __init__(self) -> None:
        self.builders = {
            "dashboard": DashboardContextBuilder(),
            "timeseries": TimeseriesContextBuilder(),
            "realtime": RealtimeContextBuilder(),
            "spatial": SpatialContextBuilder(),
            "od": ODContextBuilder(),
            "station": StationContextBuilder(),
        }

    def build(self, page: str, filters: FilterParams) -> PageContext:
        builder = self.builders.get(page)
        if not builder:
            raise ValueError(f"Unsupported AI page context: {page}")
        return builder.build(filters)


context_builders = ContextBuilderRegistry()
