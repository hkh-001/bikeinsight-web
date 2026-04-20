from __future__ import annotations

from typing import Any

from app.api.schemas.common import FilterParams
from app.services.analytics_service import analytics_service


def _trim_text(text: str, limit: int = 180) -> str:
    clean = " ".join(str(text).split())
    return clean if len(clean) <= limit else clean[: limit - 3].rstrip() + "..."


def get_compare_window(filters: FilterParams) -> dict[str, Any]:
    compare = analytics_service.compare_windows(filters)
    current = compare.get("current", 0)
    previous = compare.get("previous", 0)
    change_rate = compare.get("change_rate", 0)
    return {
        "summary": _trim_text(
            f"Current window {current} versus previous {previous}; change rate {change_rate}.", 140
        ),
        "top_items": [
            {"label": "current_window", "value": current},
            {"label": "previous_window", "value": previous},
            {"label": "change_rate", "value": change_rate},
        ],
        "counts": {"current_window": current, "previous_window": previous},
        "highlights": [{"change_rate": change_rate}],
    }


def get_realtime_alerts(filters: FilterParams) -> dict[str, Any]:
    alerts = analytics_service.realtime_alerts(2, 2)
    top_alerts = alerts[:3]
    summary = (
        f"Top alert station is {top_alerts[0].get('station_name')}; "
        f"{len(alerts)} alert stations in the current realtime snapshot."
        if top_alerts
        else "No realtime alert stations were found in the current snapshot."
    )
    return {
        "summary": _trim_text(summary, 140),
        "top_items": [
            {
                "station_name": item.get("station_name"),
                "status": item.get("status"),
                "available_bikes": item.get("available_bikes"),
                "available_docks": item.get("available_docks"),
            }
            for item in top_alerts
        ],
        "counts": {"alert_count": len(alerts)},
        "highlights": [
            {"station_name": item.get("station_name"), "status": item.get("status")}
            for item in top_alerts[:2]
        ],
    }


def get_dashboard_hotspots_summary(filters: FilterParams) -> dict[str, Any]:
    hotspots = analytics_service.hotspots(filters)
    top_hotspots = hotspots[:3]
    summary = (
        f"Top hotspot is {top_hotspots[0].get('station_name')} with {top_hotspots[0].get('ride_count', 0)} rides; "
        f"{len(hotspots)} hotspot stations in the current filter."
        if top_hotspots
        else "No hotspot stations were found in the current filter."
    )
    return {
        "summary": _trim_text(summary, 140),
        "top_items": [
            {
                "station_name": item.get("station_name"),
                "ride_count": item.get("ride_count"),
                "region_name": item.get("region_name"),
            }
            for item in top_hotspots
        ],
        "counts": {"hotspot_count": len(hotspots)},
        "highlights": [
            {"station_name": item.get("station_name"), "ride_count": item.get("ride_count")}
            for item in top_hotspots[:2]
        ],
    }


def get_station_profile_summary(filters: FilterParams, station_id: str | None = None) -> dict[str, Any]:
    if not station_id:
        return {
            "summary": "No station is currently selected for station-profile analysis.",
            "top_items": [],
            "counts": {},
            "highlights": [],
        }
    profile = analytics_service.station_profile(station_id, filters)
    station = profile.get("station", {}) if isinstance(profile, dict) else {}
    depart_count = profile.get("depart_count", 0)
    arrive_count = profile.get("arrive_count", 0)
    net_outflow = profile.get("net_outflow", 0)
    peak_hour = profile.get("peak_hour", "N/A")
    direction = "outbound" if (net_outflow or 0) > 0 else "inbound" if (net_outflow or 0) < 0 else "balanced"
    summary = (
        f"{station.get('station_name', 'This station')} is primarily {direction}; "
        f"departures {depart_count}, arrivals {arrive_count}, net outflow {net_outflow}, peak hour {peak_hour}."
    )
    return {
        "summary": _trim_text(summary, 160),
        "top_items": [
            {
                "station_name": station.get("station_name"),
                "region_name": station.get("region_name"),
                "direction": direction,
                "peak_hour": peak_hour,
            }
        ],
        "counts": {
            "depart_count": depart_count,
            "arrive_count": arrive_count,
        },
        "highlights": [
            {"net_outflow": net_outflow},
            {"peak_hour": peak_hour},
        ],
    }


TOOLS = {
    "get_compare_window": get_compare_window,
    "get_realtime_alerts": get_realtime_alerts,
    "get_dashboard_hotspots_summary": get_dashboard_hotspots_summary,
    "get_station_profile_summary": get_station_profile_summary,
}
