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


def get_spatial_distribution_summary(filters: FilterParams) -> dict[str, Any]:
    station_points = analytics_service.station_points(filters)
    heatmap = analytics_service.heatmap(filters)
    regions = analytics_service.regions()
    top_hotspots = sorted(heatmap, key=lambda item: item.get("intensity", 0), reverse=True)[:3]
    top_region = max(regions, key=lambda item: item.get("station_count", 0)) if regions else {}
    hotspot_count = sum(1 for item in heatmap if (item.get("intensity", 0) or 0) > 0)
    if top_hotspots and top_region:
        summary = (
            f"Current spatial distribution covers {len(station_points)} stations across {len(regions)} regions; "
            f"the broadest region is {top_region.get('region_name')} with {top_region.get('station_count', 0)} stations, "
            f"and the top hotspot is {top_hotspots[0].get('station_name')} with intensity {top_hotspots[0].get('intensity', 0)}."
        )
    elif top_hotspots:
        summary = (
            f"Current spatial distribution covers {len(station_points)} stations across {len(regions)} regions; "
            f"top hotspot is {top_hotspots[0].get('station_name')} with intensity {top_hotspots[0].get('intensity', 0)}."
        )
    else:
        summary = (
            f"Current spatial distribution covers {len(station_points)} stations across {len(regions)} regions; "
            "no strong hotspots are visible in the current filter."
        )
    return {
        "summary": _trim_text(summary, 160),
        "top_items": [
            {
                "station_name": item.get("station_name"),
                "intensity": item.get("intensity"),
            }
            for item in top_hotspots
        ],
        "counts": {
            "station_count": len(station_points),
            "region_count": len(regions),
            "hotspot_count": hotspot_count,
        },
        "highlights": [
            {"top_region": top_region.get("region_name"), "station_count": top_region.get("station_count")}
            if top_region
            else {},
            {"top_hotspot": top_hotspots[0].get("station_name"), "intensity": top_hotspots[0].get("intensity")}
            if top_hotspots
            else {},
        ],
    }


def get_od_corridor_summary(filters: FilterParams) -> dict[str, Any]:
    flows = analytics_service.od_flows(filters)
    corridors = analytics_service.corridors(filters)
    matrix = analytics_service.od_matrix(filters)
    links = matrix.get("links", []) if isinstance(matrix, dict) else []
    top_corridors = corridors[:3]
    top_corridor = top_corridors[0] if top_corridors else {}
    top_pair = links[0] if links else {}

    if top_corridor and top_pair:
        summary = (
            f"Current OD structure shows {len(flows)} flows and {len(corridors)} corridors; "
            f"top corridor is {top_corridor.get('corridor')} with flow count {top_corridor.get('flow_count', 0)}, "
            f"and the strongest OD relationship is {top_pair.get('source')} to {top_pair.get('target')} with value {top_pair.get('value', 0)}."
        )
    elif top_corridor:
        summary = (
            f"Current OD structure shows {len(flows)} flows and {len(corridors)} corridors; "
            f"top corridor is {top_corridor.get('corridor')} with flow count {top_corridor.get('flow_count', 0)}."
        )
    else:
        summary = (
            f"Current OD structure shows {len(flows)} flows and {len(corridors)} corridors; "
            "no strong corridor signal is visible in the current filter."
        )

    return {
        "summary": _trim_text(summary, 180),
        "top_items": [
            {
                "corridor": item.get("corridor"),
                "flow_count": item.get("flow_count"),
            }
            for item in top_corridors
        ],
        "counts": {
            "flow_count": len(flows),
            "corridor_count": len(corridors),
            "matrix_pair_count": len(links),
        },
        "highlights": [
            {
                "strongest_od_relationship": (
                    f"{top_pair.get('source')} -> {top_pair.get('target')}" if top_pair else None
                ),
                "value": top_pair.get("value") if top_pair else None,
            },
            {
                "top_corridor": top_corridor.get("corridor") if top_corridor else None,
                "flow_count": top_corridor.get("flow_count") if top_corridor else None,
            },
        ],
    }


TOOLS = {
    "get_compare_window": get_compare_window,
    "get_realtime_alerts": get_realtime_alerts,
    "get_dashboard_hotspots_summary": get_dashboard_hotspots_summary,
    "get_station_profile_summary": get_station_profile_summary,
    "get_spatial_distribution_summary": get_spatial_distribution_summary,
    "get_od_corridor_summary": get_od_corridor_summary,
}
