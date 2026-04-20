from __future__ import annotations


def route_tools(page: str, question: str, task_type: str) -> list[str]:
    lowered = " ".join(question.strip().lower().split())
    selected: list[str] = []

    def add(tool_name: str) -> None:
        if tool_name not in selected and len(selected) < 2:
            selected.append(tool_name)

    if page == "timeseries":
        compare_tokens = ("current window", "previous window", "compare", "changed most", "change rate")
        if task_type == "compare_window_focus" or any(token in lowered for token in compare_tokens):
            add("get_compare_window")

    if page == "realtime":
        alert_tokens = ("alert", "right now", "attention", "snapshot", "station matters most")
        if task_type in {"realtime_snapshot_focus", "anomaly_focus", "priority_entity_focus"} and any(
            token in lowered for token in alert_tokens
        ):
            add("get_realtime_alerts")

    if page == "dashboard":
        hotspot_tokens = ("station matters most", "hotspot", "stands out", "attention")
        if task_type in {"summary_synthesis", "priority_entity_focus", "anomaly_focus"} and any(
            token in lowered for token in hotspot_tokens
        ):
            add("get_dashboard_hotspots_summary")

    if page == "station":
        station_tokens = ("about this station", "pay attention", "outbound", "inbound", "station profile", "unusual")
        if task_type in {"summary_synthesis", "priority_entity_focus", "anomaly_focus"} and any(
            token in lowered for token in station_tokens
        ):
            add("get_station_profile_summary")

    if page == "spatial":
        spatial_tokens = ("spatial distribution", "region", "hotspot", "map", "spatial pattern", "spread", "concentrated")
        if task_type in {"summary_synthesis", "priority_entity_focus", "anomaly_focus", "trend_interpretation"} and any(
            token in lowered for token in spatial_tokens
        ):
            add("get_spatial_distribution_summary")

    if page == "od":
        od_tokens = ("flow pattern", "corridor", "od relationship", "origin destination", "od view", "structural takeaway", "flow anomaly")
        if task_type in {"summary_synthesis", "priority_entity_focus", "anomaly_focus", "trend_interpretation"} and any(
            token in lowered for token in od_tokens
        ):
            add("get_od_corridor_summary")

    return selected
