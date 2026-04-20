from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AskPlan:
    task_type: str
    context_slots: tuple[str, ...]
    page_metric_keys: tuple[str, ...]


_TASK_CONFIG: dict[str, dict[str, AskPlan]] = {
    "dashboard": {
        "summary_synthesis": AskPlan(
            task_type="summary_synthesis",
            context_slots=("page_summary", "priority_entities", "filters"),
            page_metric_keys=(),
        ),
        "trend_interpretation": AskPlan(
            task_type="trend_interpretation",
            context_slots=("primary_chart", "page_summary", "filters"),
            page_metric_keys=(),
        ),
        "priority_entity_focus": AskPlan(
            task_type="priority_entity_focus",
            context_slots=("priority_entities", "page_summary"),
            page_metric_keys=(),
        ),
        "anomaly_focus": AskPlan(
            task_type="anomaly_focus",
            context_slots=("page_summary", "primary_chart", "priority_entities"),
            page_metric_keys=(),
        ),
        "out_of_scope": AskPlan(
            task_type="out_of_scope",
            context_slots=("page_summary", "filters"),
            page_metric_keys=(),
        ),
    },
    "timeseries": {
        "summary_synthesis": AskPlan(
            task_type="summary_synthesis",
            context_slots=("page_summary", "page_metrics", "filters"),
            page_metric_keys=("current_window", "previous_window", "change_rate"),
        ),
        "trend_interpretation": AskPlan(
            task_type="trend_interpretation",
            context_slots=("primary_chart", "page_summary"),
            page_metric_keys=(),
        ),
        "compare_window_focus": AskPlan(
            task_type="compare_window_focus",
            context_slots=("page_metrics", "primary_chart", "page_summary"),
            page_metric_keys=("current_window", "previous_window", "change_rate"),
        ),
        "priority_entity_focus": AskPlan(
            task_type="priority_entity_focus",
            context_slots=("priority_entities", "secondary_charts"),
            page_metric_keys=(),
        ),
        "anomaly_focus": AskPlan(
            task_type="anomaly_focus",
            context_slots=("page_metrics", "primary_chart", "secondary_charts"),
            page_metric_keys=("current_window", "previous_window", "change_rate"),
        ),
        "out_of_scope": AskPlan(
            task_type="out_of_scope",
            context_slots=("page_summary", "filters"),
            page_metric_keys=(),
        ),
    },
    "realtime": {
        "summary_synthesis": AskPlan(
            task_type="summary_synthesis",
            context_slots=("page_summary", "page_metrics"),
            page_metric_keys=("snapshot_time", "alert_station_count", "realtime_source"),
        ),
        "trend_interpretation": AskPlan(
            task_type="trend_interpretation",
            context_slots=("primary_chart", "page_summary"),
            page_metric_keys=(),
        ),
        "priority_entity_focus": AskPlan(
            task_type="priority_entity_focus",
            context_slots=("priority_entities", "page_summary"),
            page_metric_keys=(),
        ),
        "anomaly_focus": AskPlan(
            task_type="anomaly_focus",
            context_slots=("page_metrics", "priority_entities", "primary_chart"),
            page_metric_keys=("snapshot_time", "alert_station_count", "realtime_source"),
        ),
        "realtime_snapshot_focus": AskPlan(
            task_type="realtime_snapshot_focus",
            context_slots=("page_metrics", "page_summary", "priority_entities"),
            page_metric_keys=("snapshot_time", "alert_station_count", "realtime_source"),
        ),
        "out_of_scope": AskPlan(
            task_type="out_of_scope",
            context_slots=("page_summary", "filters"),
            page_metric_keys=(),
        ),
    },
    "station": {
        "summary_synthesis": AskPlan(
            task_type="summary_synthesis",
            context_slots=("page_summary", "page_metrics", "priority_entities"),
            page_metric_keys=("station_name", "depart_count", "arrive_count", "net_outflow", "peak_hour"),
        ),
        "trend_interpretation": AskPlan(
            task_type="trend_interpretation",
            context_slots=("primary_chart", "page_summary", "page_metrics"),
            page_metric_keys=("station_name", "peak_hour"),
        ),
        "priority_entity_focus": AskPlan(
            task_type="priority_entity_focus",
            context_slots=("priority_entities", "page_metrics"),
            page_metric_keys=("station_name", "depart_count", "arrive_count", "net_outflow", "peak_hour"),
        ),
        "anomaly_focus": AskPlan(
            task_type="anomaly_focus",
            context_slots=("page_metrics", "priority_entities", "primary_chart"),
            page_metric_keys=("station_name", "depart_count", "arrive_count", "net_outflow", "peak_hour"),
        ),
        "out_of_scope": AskPlan(
            task_type="out_of_scope",
            context_slots=("page_summary", "filters"),
            page_metric_keys=(),
        ),
    },
    "spatial": {
        "summary_synthesis": AskPlan(
            task_type="summary_synthesis",
            context_slots=("page_summary", "primary_chart", "page_metrics", "filters"),
            page_metric_keys=("station_count", "region_count", "hotspot_count"),
        ),
        "trend_interpretation": AskPlan(
            task_type="trend_interpretation",
            context_slots=("primary_chart", "page_summary", "page_metrics"),
            page_metric_keys=("station_count", "region_count", "hotspot_count"),
        ),
        "priority_entity_focus": AskPlan(
            task_type="priority_entity_focus",
            context_slots=("priority_entities", "primary_chart", "page_metrics"),
            page_metric_keys=("hotspot_count",),
        ),
        "anomaly_focus": AskPlan(
            task_type="anomaly_focus",
            context_slots=("page_summary", "primary_chart", "priority_entities", "page_metrics"),
            page_metric_keys=("station_count", "region_count", "hotspot_count"),
        ),
        "out_of_scope": AskPlan(
            task_type="out_of_scope",
            context_slots=("page_summary", "filters"),
            page_metric_keys=(),
        ),
    },
    "od": {
        "summary_synthesis": AskPlan(
            task_type="summary_synthesis",
            context_slots=("page_summary", "primary_chart", "page_metrics", "filters"),
            page_metric_keys=("flow_count", "corridor_count", "matrix_pair_count"),
        ),
        "trend_interpretation": AskPlan(
            task_type="trend_interpretation",
            context_slots=("primary_chart", "page_summary", "page_metrics"),
            page_metric_keys=("flow_count", "corridor_count", "matrix_pair_count"),
        ),
        "priority_entity_focus": AskPlan(
            task_type="priority_entity_focus",
            context_slots=("priority_entities", "primary_chart", "page_metrics"),
            page_metric_keys=("corridor_count", "matrix_pair_count"),
        ),
        "anomaly_focus": AskPlan(
            task_type="anomaly_focus",
            context_slots=("page_summary", "primary_chart", "priority_entities", "page_metrics"),
            page_metric_keys=("flow_count", "corridor_count", "matrix_pair_count"),
        ),
        "out_of_scope": AskPlan(
            task_type="out_of_scope",
            context_slots=("page_summary", "filters"),
            page_metric_keys=(),
        ),
    },
}


def plan_ask(page: str, question: str, intent: str) -> AskPlan:
    lowered = " ".join(question.strip().lower().split())
    config = _TASK_CONFIG.get(page, {})

    if intent == "out_of_scope":
        return config["out_of_scope"]

    if intent == "entity_followup":
        return config["priority_entity_focus"]

    anomaly_tokens = ("anomaly", "unusual", "outlier", "deserves the most attention")
    if any(token in lowered for token in anomaly_tokens):
        return config["anomaly_focus"]

    if page == "timeseries":
        compare_tokens = ("current window", "previous window", "compare", "changed most", "change rate")
        if any(token in lowered for token in compare_tokens):
            return config["compare_window_focus"]

    if page == "realtime":
        snapshot_tokens = ("right now", "snapshot", "live", "current state")
        if any(token in lowered for token in snapshot_tokens):
            return config["realtime_snapshot_focus"]

    if page == "station":
        station_summary_tokens = ("about this station", "pay attention", "station profile", "outbound", "inbound")
        if any(token in lowered for token in station_summary_tokens):
            return config["summary_synthesis"]
        station_anomaly_tokens = ("unusual", "anomaly", "outlier", "behaving unusually")
        if any(token in lowered for token in station_anomaly_tokens):
            return config["anomaly_focus"]

    if page == "spatial":
        spatial_region_tokens = ("which region", "region deserves", "region matters most")
        if any(token in lowered for token in spatial_region_tokens):
            return config["summary_synthesis"]
        spatial_entity_tokens = ("which stations", "hotspot", "hotspots")
        if any(token in lowered for token in spatial_entity_tokens):
            return config["priority_entity_focus"]
        spatial_anomaly_tokens = ("unusual spatial pattern", "anomaly", "outlier")
        if any(token in lowered for token in spatial_anomaly_tokens):
            return config["anomaly_focus"]
        spatial_map_tokens = ("on the map", "map right now", "spatial distribution", "spread out", "concentrated")
        if any(token in lowered for token in spatial_map_tokens):
            return config["trend_interpretation"]

    if page == "od":
        od_entity_tokens = ("which corridor", "strongest od relationship", "origin destination", "od relationship")
        if any(token in lowered for token in od_entity_tokens):
            return config["priority_entity_focus"]
        od_anomaly_tokens = ("od view", "flow anomaly", "structural anomaly", "anomaly")
        if any(token in lowered for token in od_anomaly_tokens):
            return config["anomaly_focus"]
        od_flow_tokens = ("flow pattern", "structural takeaway", "main structural", "current od")
        if any(token in lowered for token in od_flow_tokens):
            return config["trend_interpretation"]

    if intent == "chart_explain":
        return config["trend_interpretation"]

    return config["summary_synthesis"]
