from __future__ import annotations

import importlib.util
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from app.api.schemas.common import FilterParams
from app.core.config import settings
from app.core.exceptions import AppError
from app.realtime.provider import GbfsRealtimeProvider, MockRealtimeProvider


def _has_duckdb() -> bool:
    return importlib.util.find_spec("duckdb") is not None


@dataclass
class DataFrames:
    trips: pd.DataFrame
    stations: pd.DataFrame
    realtime: pd.DataFrame


@dataclass
class RealtimeState:
    source: str
    fallback_in_use: bool
    active_snapshot_time: str | None
    validation_report: dict[str, Any]
    last_refresh_error: str | None = None


class BikeDataRepository:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or settings.raw_dir
        self.backend_mode = "duckdb" if self._duckdb_ready() else "pandas"
        self._mock_provider = MockRealtimeProvider(self.root / "realtime_station_snapshot.json")
        self._gbfs_provider = GbfsRealtimeProvider(self.root / "gbfs")
        self.realtime_state = RealtimeState(
            source="mock",
            fallback_in_use=True,
            active_snapshot_time=None,
            validation_report={},
            last_refresh_error=None,
        )
        self._stations_frame = pd.DataFrame()
        self.frames = self._load_frames()

    def _duckdb_ready(self) -> bool:
        if not _has_duckdb() or not settings.duckdb_path.exists():
            return False
        try:
            import duckdb

            conn = duckdb.connect(str(settings.duckdb_path), read_only=True)
            existing_tables = {
                row[0]
                for row in conn.execute(
                    "select table_name from information_schema.tables where table_schema = 'main'"
                ).fetchall()
            }
            conn.close()
            required = {"trips_clean", "station_dim", "od_agg", "station_daily_profile"}
            return required.issubset(existing_tables)
        except Exception:
            return False

    def _load_frames(self) -> DataFrames:
        if self.backend_mode == "duckdb":
            trips = pd.DataFrame()
            stations = self._duckdb_query("select * from station_dim")
            stations = self._enrich_station_frame(stations)
        else:
            trips = pd.read_csv(self.root / "trips_sample.csv", parse_dates=["start_time", "end_time", "start_date"])
            stations = pd.read_csv(self.root / "station_dim.csv")
            trips["duration_sec"] = trips["duration_sec"].astype(int)
            trips["start_hour"] = trips["start_time"].dt.hour
            trips["weekday"] = trips["start_time"].dt.day_name()
        self._stations_frame = stations.copy()
        realtime = self._load_realtime_frame()
        return DataFrames(trips=trips, stations=stations, realtime=realtime)

    def reload(self) -> None:
        self.backend_mode = "duckdb" if self._duckdb_ready() else "pandas"
        self.frames = self._load_frames()

    def _realtime_table_exists(self) -> bool:
        if self.backend_mode != "duckdb":
            return False
        tables = self._duckdb_query(
            """
            select table_name
            from information_schema.tables
            where table_schema = 'main' and table_name = 'realtime_station_snapshot'
            """
        )
        return not tables.empty

    def _load_realtime_frame(self) -> pd.DataFrame:
        if self._realtime_table_exists():
            realtime = self._duckdb_query("select * from realtime_station_snapshot")
            snapshot_time = str(realtime["snapshot_time"].iloc[0]) if not realtime.empty else None
            validation_report: dict[str, Any] = {}
            if not realtime.empty:
                try:
                    _, validation_report = self._validate_realtime_join(realtime)
                except AppError as exc:
                    validation_report = exc.details if isinstance(exc.details, dict) else {}
            self.realtime_state = RealtimeState(
                source="gbfs",
                fallback_in_use=False,
                active_snapshot_time=snapshot_time,
                validation_report=validation_report,
                last_refresh_error=None,
            )
            return realtime
        realtime = self._mock_provider.fetch_snapshot()
        snapshot_time = str(realtime["snapshot_time"].iloc[0]) if not realtime.empty else None
        self.realtime_state = RealtimeState(
            source="mock",
            fallback_in_use=True,
            active_snapshot_time=snapshot_time,
            validation_report={},
            last_refresh_error=None,
        )
        return realtime

    def _enrich_station_frame(self, stations: pd.DataFrame) -> pd.DataFrame:
        station_info_path = self.root / "gbfs" / "station_information.json"
        if not station_info_path.exists():
            return stations
        payload = json.loads(station_info_path.read_text(encoding="utf-8"))
        station_info = pd.DataFrame(payload.get("data", {}).get("stations", []))
        if station_info.empty:
            return stations
        station_info = station_info.rename(
            columns={
                "station_id": "station_info_station_id",
                "external_id": "station_info_external_id",
                "short_name": "station_info_short_name",
                "name": "station_info_name",
                "lat": "station_info_lat",
                "lon": "station_info_lng",
                "capacity": "station_info_capacity",
                "region_id": "station_info_region_id",
            }
        )
        station_info["station_info_short_name"] = station_info["station_info_short_name"].astype(str)
        enriched = stations.merge(
            station_info[
                [
                    "station_info_station_id",
                    "station_info_external_id",
                    "station_info_short_name",
                    "station_info_name",
                    "station_info_lat",
                    "station_info_lng",
                    "station_info_capacity",
                    "station_info_region_id",
                ]
            ],
            left_on="station_id",
            right_on="station_info_short_name",
            how="left",
        )
        if "gbfs_station_id" not in enriched.columns:
            enriched["gbfs_station_id"] = None
        enriched["gbfs_station_id"] = enriched["station_info_station_id"].combine_first(enriched["gbfs_station_id"])
        enriched["station_name"] = enriched["station_info_name"].combine_first(enriched["station_name"])
        enriched["lat"] = enriched["station_info_lat"].combine_first(enriched["lat"])
        enriched["lng"] = enriched["station_info_lng"].combine_first(enriched["lng"])
        enriched["capacity"] = enriched["station_info_capacity"].combine_first(enriched["capacity"])
        enriched["region_id"] = enriched["station_info_region_id"].astype("string").combine_first(enriched["region_id"].astype("string"))
        drop_columns = [
            "station_info_station_id",
            "station_info_external_id",
            "station_info_short_name",
            "station_info_name",
            "station_info_lat",
            "station_info_lng",
            "station_info_capacity",
            "station_info_region_id",
        ]
        return enriched.drop(columns=[column for column in drop_columns if column in enriched.columns])

    def _duckdb_query(self, sql: str, params: list[Any] | None = None) -> pd.DataFrame:
        import duckdb

        conn = duckdb.connect(str(settings.duckdb_path), read_only=True)
        try:
            if params:
                return conn.execute(sql, params).df()
            return conn.execute(sql).df()
        finally:
            conn.close()

    def _make_in_clause(self, values: list[str]) -> str:
        return ", ".join(["?"] * len(values))

    def _build_trip_where_sql(self, filters: FilterParams, alias: str = "t") -> tuple[str, list[Any]]:
        clauses: list[str] = []
        params: list[Any] = []

        if filters.start_date:
            clauses.append(f"date({alias}.start_date) >= ?")
            params.append(str(filters.start_date))
        if filters.end_date:
            clauses.append(f"date({alias}.start_date) <= ?")
            params.append(str(filters.end_date))
        if filters.station_ids:
            in_clause = self._make_in_clause(filters.station_ids)
            clauses.append(
                f"({alias}.start_station_id in ({in_clause}) or {alias}.end_station_id in ({in_clause}))"
            )
            params.extend(filters.station_ids)
            params.extend(filters.station_ids)
        if filters.region_ids:
            region_clause = self._make_in_clause(filters.region_ids)
            clauses.append(
                f"""(
                    {alias}.start_station_id in (select station_id from station_dim where region_id in ({region_clause}))
                    or {alias}.end_station_id in (select station_id from station_dim where region_id in ({region_clause}))
                )"""
            )
            params.extend(filters.region_ids)
            params.extend(filters.region_ids)
        if filters.user_type:
            clauses.append(f"{alias}.user_type = ?")
            params.append(filters.user_type)
        if filters.bike_type:
            clauses.append(f"{alias}.bike_type = ?")
            params.append(filters.bike_type)

        return (" where " + " and ".join(clauses)) if clauses else "", params

    def refresh_realtime(self) -> dict:
        previous_snapshot_time = self._read_active_snapshot_time()
        try:
            fetch_result = self._gbfs_provider.fetch_station_status()
            normalized = self._normalize_realtime_payload(fetch_result.payload)
            join_key, validation_report = self._validate_realtime_join(normalized)
            self._replace_realtime_snapshot(normalized)
            self.frames.realtime = normalized
            self.realtime_state = RealtimeState(
                source="gbfs",
                fallback_in_use=False,
                active_snapshot_time=str(normalized["snapshot_time"].iloc[0]),
                validation_report=validation_report,
                last_refresh_error=None,
            )
            return {
                "status": "refreshed",
                "message": "Realtime snapshot refreshed from official GBFS station_status.",
                "snapshot_time": str(normalized["snapshot_time"].iloc[0]),
                "active_snapshot_time": str(normalized["snapshot_time"].iloc[0]),
                "fallback_in_use": False,
                "realtime_source": "gbfs",
                "join_key": join_key,
                "validation_report": validation_report,
                "source_url": fetch_result.source_url,
            }
        except AppError as exc:
            self.realtime_state.fallback_in_use = True
            self.realtime_state.last_refresh_error = exc.message
            return {
                "status": "failed",
                "message": exc.message,
                "active_snapshot_time": previous_snapshot_time,
                "fallback_in_use": True,
                "realtime_source": self.realtime_state.source,
                "details": exc.details,
            }
        except Exception as exc:
            self.realtime_state.fallback_in_use = True
            self.realtime_state.last_refresh_error = str(exc)
            return {
                "status": "failed",
                "message": "Realtime refresh failed and the previous snapshot remains active.",
                "active_snapshot_time": previous_snapshot_time,
                "fallback_in_use": True,
                "realtime_source": self.realtime_state.source,
                "details": {"error": str(exc)},
            }

    def _get_station(self, station_id: str) -> dict:
        station_df = self.frames.stations[self.frames.stations["station_id"].astype(str) == str(station_id)]
        if station_df.empty:
            raise AppError(404, "STATION_NOT_FOUND", f"Station '{station_id}' was not found.")
        return station_df.iloc[0].to_dict()

    def _apply_filters(self, filters: FilterParams) -> pd.DataFrame:
        df = self.frames.trips.copy()
        if filters.start_date:
            df = df[df["start_date"] >= pd.Timestamp(filters.start_date)]
        if filters.end_date:
            df = df[df["start_date"] <= pd.Timestamp(filters.end_date)]
        if filters.station_ids:
            df = df[
                df["start_station_id"].isin(filters.station_ids)
                | df["end_station_id"].isin(filters.station_ids)
            ]
        if filters.region_ids:
            stations = self.frames.stations
            region_station_ids = stations[stations["region_id"].isin(filters.region_ids)]["station_id"]
            df = df[
                df["start_station_id"].isin(region_station_ids)
                | df["end_station_id"].isin(region_station_ids)
            ]
        if filters.user_type:
            df = df[df["user_type"] == filters.user_type]
        if filters.bike_type:
            df = df[df["bike_type"] == filters.bike_type]
        return df

    def _normalize_realtime_payload(self, payload: dict) -> pd.DataFrame:
        stations = payload.get("data", {}).get("stations", [])
        if not stations:
            raise AppError(502, "GBFS_EMPTY_STATUS", "Official station_status feed returned no stations.")

        df = pd.DataFrame(stations)
        required = {
            "station_id",
            "num_bikes_available",
            "num_docks_available",
            "is_installed",
            "is_renting",
            "is_returning",
            "last_reported",
        }
        missing = sorted(required.difference(df.columns))
        if missing:
            raise AppError(502, "GBFS_INVALID_STATUS", "Official station_status feed is missing required fields.", {"missing_fields": missing})

        header_last_updated = payload.get("last_updated")
        if header_last_updated:
            snapshot_time = datetime.fromtimestamp(int(header_last_updated), tz=timezone.utc).isoformat()
        else:
            snapshot_time = datetime.now(timezone.utc).isoformat()

        normalized = pd.DataFrame(
            {
                "station_id": df["station_id"].astype(str),
                "num_bikes_available": pd.to_numeric(df["num_bikes_available"], errors="coerce").fillna(0).astype(int),
                "num_docks_available": pd.to_numeric(df["num_docks_available"], errors="coerce").fillna(0).astype(int),
                "available_bikes": pd.to_numeric(df["num_bikes_available"], errors="coerce").fillna(0).astype(int),
                "available_docks": pd.to_numeric(df["num_docks_available"], errors="coerce").fillna(0).astype(int),
                "is_installed": pd.to_numeric(df["is_installed"], errors="coerce").fillna(0).astype(int),
                "is_renting": pd.to_numeric(df["is_renting"], errors="coerce").fillna(0).astype(int),
                "is_returning": pd.to_numeric(df["is_returning"], errors="coerce").fillna(0).astype(int),
                "last_reported": pd.to_numeric(df["last_reported"], errors="coerce").fillna(0).astype(int),
            }
        )
        normalized["status"] = normalized.apply(
            lambda row: "offline"
            if int(row["is_installed"]) == 0
            else "online"
            if int(row["is_renting"]) == 1 and int(row["is_returning"]) == 1
            else "degraded",
            axis=1,
        )
        normalized["snapshot_time"] = snapshot_time
        normalized["last_reported_time"] = pd.to_datetime(normalized["last_reported"], unit="s", utc=True).dt.strftime("%Y-%m-%dT%H:%M:%S%z")
        return normalized

    def _candidate_join_report(self, station_ids: pd.Series, left_key: str, stations: pd.DataFrame | None = None) -> dict[str, Any]:
        statuses = pd.DataFrame({"station_id": station_ids.astype(str).dropna().unique()})
        total = int(len(statuses))
        stations = (stations if stations is not None else self._stations_frame).copy()
        if left_key not in stations.columns:
            return {
                "join_key": left_key,
                "total_station_count": total,
                "matched_station_count": 0,
                "matched_station_ratio": 0,
                "matched_name_ratio": 0,
                "matched_coord_ratio": 0,
                "matched_region_ratio": 0,
                "unmatched_station_ids": statuses["station_id"].astype(str).head(10).tolist(),
            }
        candidate = stations.copy()
        candidate[left_key] = candidate[left_key].astype(str)
        joined = statuses.merge(candidate, left_on="station_id", right_on=left_key, how="left")
        matched = joined["station_name"].notna()
        coords = joined["lat"].notna() & joined["lng"].notna()
        regions = joined["region_id"].notna() & joined["region_name"].notna()
        unmatched_ids = joined.loc[~matched, "station_id_x"].astype(str).head(10).tolist() if "station_id_x" in joined.columns else joined.loc[~matched, "station_id"].astype(str).head(10).tolist()
        return {
            "join_key": left_key,
            "total_station_count": total,
            "matched_station_count": int(matched.sum()),
            "matched_station_ratio": 0 if total == 0 else round(float(matched.mean()), 4),
            "matched_name_ratio": 0 if total == 0 else round(float(matched.mean()), 4),
            "matched_coord_ratio": 0 if total == 0 else round(float(coords.mean()), 4),
            "matched_region_ratio": 0 if total == 0 else round(float(regions.mean()), 4),
            "unmatched_station_ids": unmatched_ids,
        }

    def _validate_realtime_join(self, realtime_df: pd.DataFrame, stations: pd.DataFrame | None = None) -> tuple[str, dict[str, Any]]:
        station_ids = realtime_df["station_id"]
        report_station_id = self._candidate_join_report(station_ids, "station_id", stations)
        report_gbfs_station_id = self._candidate_join_report(station_ids, "gbfs_station_id", stations)
        candidates = [report_station_id, report_gbfs_station_id]
        best = max(candidates, key=lambda item: (item["matched_coord_ratio"], item["matched_station_ratio"]))
        validation_report = {
            "total_realtime_station_count": int(station_ids.astype(str).nunique()),
            "chosen_join_key": best["join_key"],
            "candidates": candidates,
        }
        if best["matched_coord_ratio"] < 0.95:
            raise AppError(
                502,
                "GBFS_JOIN_COVERAGE_TOO_LOW",
                "Realtime station_status could not be safely joined to station_dim.",
                validation_report,
            )
        return best["join_key"], validation_report

    def _replace_realtime_snapshot(self, realtime_df: pd.DataFrame) -> None:
        import duckdb

        if self.backend_mode != "duckdb":
            raise AppError(500, "REALTIME_DUCKDB_REQUIRED", "Realtime GBFS snapshot requires DuckDB mode.")

        conn = duckdb.connect(str(settings.duckdb_path))
        conn.register("realtime_snapshot_df", realtime_df)
        try:
            conn.execute("begin transaction")
            conn.execute(
                """
                create temp table realtime_station_snapshot_stage as
                select
                    station_id,
                    num_bikes_available,
                    num_docks_available,
                    available_bikes,
                    available_docks,
                    is_installed,
                    is_renting,
                    is_returning,
                    last_reported,
                    last_reported_time,
                    status,
                    snapshot_time
                from realtime_snapshot_df
                """
            )
            conn.execute("create table if not exists realtime_station_snapshot as select * from realtime_station_snapshot_stage limit 0")
            conn.execute("delete from realtime_station_snapshot")
            conn.execute("insert into realtime_station_snapshot select * from realtime_station_snapshot_stage")
            conn.execute("commit")
        except Exception:
            conn.execute("rollback")
            raise
        finally:
            conn.close()

    def _read_active_snapshot_time(self) -> str | None:
        if self._realtime_table_exists():
            existing = self._duckdb_query("select snapshot_time from realtime_station_snapshot limit 1")
            if not existing.empty:
                return str(existing.iloc[0]["snapshot_time"])
        if not self.frames.realtime.empty and "snapshot_time" in self.frames.realtime.columns:
            return str(self.frames.realtime["snapshot_time"].iloc[0])
        return None

    def get_data_coverage(self) -> dict[str, str | None]:
        if self.backend_mode == "duckdb":
            bounds = self._duckdb_query("select min(date(start_date)) as history_start_date, max(date(start_date)) as history_end_date from trips_clean")
            history_start = None if bounds.empty or pd.isna(bounds.iloc[0]["history_start_date"]) else pd.to_datetime(bounds.iloc[0]["history_start_date"]).strftime("%Y-%m-%d")
            history_end = None if bounds.empty or pd.isna(bounds.iloc[0]["history_end_date"]) else pd.to_datetime(bounds.iloc[0]["history_end_date"]).strftime("%Y-%m-%d")
        else:
            if self.frames.trips.empty:
                history_start = None
                history_end = None
            else:
                history_start = str(pd.to_datetime(self.frames.trips["start_date"]).min().date())
                history_end = str(pd.to_datetime(self.frames.trips["start_date"]).max().date())
        history_label = None if not history_start or not history_end else f"{history_start} to {history_end}"
        return {
            "history_start_date": history_start,
            "history_end_date": history_end,
            "default_start_date": history_start,
            "default_end_date": history_end,
            "history_label": history_label,
        }

    def get_overview_summary(self, filters: FilterParams) -> dict:
        if self.backend_mode == "duckdb":
            where_sql, params = self._build_trip_where_sql(filters)
            summary_sql = f"""
                select
                    count(*) as total_rides,
                    avg(duration_sec) as avg_duration_sec
                from trips_clean t
                {where_sql}
            """
            summary = self._duckdb_query(summary_sql, params).iloc[0].to_dict()
            active_sql = f"""
                select count(*) as active_station_count from (
                    select distinct start_station_id as station_id from trips_clean t {where_sql}
                    union
                    select distinct end_station_id as station_id from trips_clean t {where_sql}
                )
            """
            active = self._duckdb_query(active_sql, params + params).iloc[0]["active_station_count"]
            peak_sql = f"""
                select start_hour, count(*) as ride_count
                from trips_clean t
                {where_sql}
                group by start_hour
                order by ride_count desc, start_hour asc
                limit 1
            """
            peak_df = self._duckdb_query(peak_sql, params)
            hotspot_sql = f"""
                select s.station_name, count(*) as ride_count
                from trips_clean t
                left join station_dim s on t.start_station_id = s.station_id
                {where_sql}
                group by s.station_name
                order by ride_count desc, s.station_name asc
                limit 3
            """
            hotspots = self._duckdb_query(hotspot_sql, params)
            return {
                "total_rides": int(summary["total_rides"] or 0),
                "active_station_count": int(active or 0),
                "avg_duration_sec": None if pd.isna(summary["avg_duration_sec"]) else round(float(summary["avg_duration_sec"]), 2),
                "peak_hour": None if peak_df.empty else int(peak_df.iloc[0]["start_hour"]),
                "top_start_stations": hotspots.to_dict(orient="records"),
            }
        df = self._apply_filters(filters)
        active_station_count = len(pd.unique(pd.concat([df["start_station_id"], df["end_station_id"]])))
        peak = (
            df.groupby("start_hour")["trip_id"]
            .count()
            .reset_index(name="ride_count")
            .sort_values("ride_count", ascending=False)
            .head(1)
        )
        hotspot = (
            df.groupby("start_station_id")["trip_id"]
            .count()
            .reset_index(name="ride_count")
            .sort_values("ride_count", ascending=False)
            .merge(self.frames.stations[["station_id", "station_name"]], left_on="start_station_id", right_on="station_id")
            .head(3)
        )
        return {
            "total_rides": int(len(df)),
            "active_station_count": int(active_station_count),
            "avg_duration_sec": None if df.empty else round(float(df["duration_sec"].mean()), 2),
            "peak_hour": None if peak.empty else int(peak.iloc[0]["start_hour"]),
            "top_start_stations": hotspot[["station_name", "ride_count"]].to_dict(orient="records"),
        }

    def get_kpi_trend(self, filters: FilterParams) -> list[dict]:
        if self.backend_mode == "duckdb":
            where_sql, params = self._build_trip_where_sql(filters)
            granularity_expr = {
                "hour": "date_trunc('hour', start_time)",
                "day": "date_trunc('day', start_time)",
                "week": "date_trunc('week', start_time)",
                "month": "date_trunc('month', start_time)",
            }[filters.time_granularity]
            sql = f"""
                select
                    {granularity_expr} as start_time,
                    count(*) as ride_count,
                    round(avg(duration_sec), 2) as avg_duration_sec
                from trips_clean t
                {where_sql}
                group by 1
                order by 1
            """
            trend = self._duckdb_query(sql, params)
            if trend.empty:
                return []
            trend["start_time"] = pd.to_datetime(trend["start_time"]).dt.strftime("%Y-%m-%d %H:%M:%S")
            return trend.to_dict(orient="records")
        df = self._apply_filters(filters)
        freq_map = {"hour": "H", "day": "D", "week": "W", "month": "MS"}
        trend = (
            df.set_index("start_time")
            .groupby(pd.Grouper(freq=freq_map[filters.time_granularity]))
            .agg(ride_count=("trip_id", "count"), avg_duration_sec=("duration_sec", "mean"))
            .reset_index()
        )
        trend["start_time"] = trend["start_time"].dt.strftime("%Y-%m-%d %H:%M:%S")
        trend["avg_duration_sec"] = trend["avg_duration_sec"].round(2)
        return trend.to_dict(orient="records")

    def get_hotspots(self, filters: FilterParams) -> list[dict]:
        if self.backend_mode == "duckdb":
            where_sql, params = self._build_trip_where_sql(filters)
            sql = f"""
                select
                    s.station_id,
                    s.station_name,
                    s.lat,
                    s.lng,
                    s.region_name,
                    count(*) as ride_count
                from trips_clean t
                left join station_dim s on t.start_station_id = s.station_id
                {where_sql}
                group by 1,2,3,4,5
                order by ride_count desc, s.station_name asc
                limit {int(filters.top_n)}
            """
            return self._duckdb_query(sql, params).to_dict(orient="records")
        df = self._apply_filters(filters)
        hotspots = (
            df.groupby("start_station_id")["trip_id"]
            .count()
            .reset_index(name="ride_count")
            .sort_values("ride_count", ascending=False)
            .head(filters.top_n)
            .merge(self.frames.stations, left_on="start_station_id", right_on="station_id")
        )
        return hotspots[["station_id", "station_name", "lat", "lng", "region_name", "ride_count"]].to_dict(orient="records")

    def get_rides_series(self, filters: FilterParams) -> list[dict]:
        return self.get_kpi_trend(filters)

    def get_peak_pattern(self, filters: FilterParams) -> list[dict]:
        if self.backend_mode == "duckdb":
            where_sql, params = self._build_trip_where_sql(filters)
            sql = f"""
                select start_hour, count(*) as ride_count
                from trips_clean t
                {where_sql}
                group by start_hour
                order by start_hour
            """
            return self._duckdb_query(sql, params).to_dict(orient="records")
        df = self._apply_filters(filters)
        pattern = df.groupby("start_hour")["trip_id"].count().reset_index(name="ride_count")
        return pattern.to_dict(orient="records")

    def get_compare_windows(self, filters: FilterParams) -> dict:
        if self.backend_mode == "duckdb":
            where_sql, params = self._build_trip_where_sql(filters)
            daily = self._duckdb_query(
                f"""
                select date(start_date) as start_date, count(*) as ride_count
                from trips_clean t
                {where_sql}
                group by 1
                order by 1
                """,
                params,
            )
            if daily.empty:
                return {"current": 0, "previous": 0, "change_rate": 0}
            daily["start_date"] = pd.to_datetime(daily["start_date"])
            midpoint = daily["start_date"].min() + (daily["start_date"].max() - daily["start_date"].min()) / 2
            current = int(daily[daily["start_date"] > midpoint]["ride_count"].sum())
            previous = int(daily[daily["start_date"] <= midpoint]["ride_count"].sum())
            change_rate = 0 if previous == 0 else round((current - previous) / previous, 4)
            return {"current": current, "previous": previous, "change_rate": change_rate}
        df = self._apply_filters(filters)
        if df.empty:
            return {"current": 0, "previous": 0, "change_rate": 0}
        midpoint = df["start_date"].min() + (df["start_date"].max() - df["start_date"].min()) / 2
        current = df[df["start_date"] > midpoint]
        previous = df[df["start_date"] <= midpoint]
        prev_count = len(previous)
        curr_count = len(current)
        change_rate = 0 if prev_count == 0 else round((curr_count - prev_count) / prev_count, 4)
        return {"current": curr_count, "previous": prev_count, "change_rate": change_rate}

    def get_station_points(self, filters: FilterParams) -> list[dict]:
        if self.backend_mode == "duckdb":
            hotspots = pd.DataFrame(self.get_hotspots(filters))
            stations = self.frames.stations.copy()
            if hotspots.empty:
                stations["ride_count"] = 0
                return stations.to_dict(orient="records")
            merged = stations.merge(hotspots[["station_id", "ride_count"]], on="station_id", how="left").fillna({"ride_count": 0})
            return merged.to_dict(orient="records")
        stations = self.frames.stations.copy()
        hotspots = pd.DataFrame(self.get_hotspots(filters))
        if hotspots.empty:
            stations["ride_count"] = 0
            return stations.to_dict(orient="records")
        merged = stations.merge(hotspots[["station_id", "ride_count"]], on="station_id", how="left").fillna({"ride_count": 0})
        return merged.to_dict(orient="records")

    def get_heatmap(self, filters: FilterParams) -> list[dict]:
        points = self.get_station_points(filters)
        return [
            {"lat": row["lat"], "lng": row["lng"], "intensity": row.get("ride_count", 0), "station_name": row["station_name"]}
            for row in points
        ]

    def get_regions(self) -> list[dict]:
        if self.backend_mode == "duckdb":
            sql = """
                select region_id, region_name, count(*) as station_count
                from station_dim
                group by region_id, region_name
                order by station_count desc, region_name
            """
            return self._duckdb_query(sql).to_dict(orient="records")
        region_stats = self.frames.stations.groupby(["region_id", "region_name"])["station_id"].count().reset_index(name="station_count")
        return region_stats.to_dict(orient="records")

    def get_od_flows(self, filters: FilterParams) -> list[dict]:
        if self.backend_mode == "duckdb":
            where_sql, params = self._build_trip_where_sql(filters)
            sql = f"""
                select
                    t.start_station_id,
                    t.end_station_id,
                    count(*) as flow_count,
                    so.station_name as origin_name,
                    so.lat as origin_lat,
                    so.lng as origin_lng,
                    so.region_id as origin_region_id,
                    sd.station_name as dest_name,
                    sd.lat as dest_lat,
                    sd.lng as dest_lng,
                    sd.region_id as dest_region_id
                from trips_clean t
                left join station_dim so on t.start_station_id = so.station_id
                left join station_dim sd on t.end_station_id = sd.station_id
                {where_sql}
                group by 1,2,4,5,6,7,8,9,10,11
                order by flow_count desc, origin_name asc, dest_name asc
                limit {int(filters.top_n)}
            """
            return self._duckdb_query(sql, params).to_dict(orient="records")
        df = self._apply_filters(filters)
        flows = (
            df.groupby(["start_station_id", "end_station_id"])["trip_id"]
            .count()
            .reset_index(name="flow_count")
            .sort_values("flow_count", ascending=False)
            .head(filters.top_n)
        )
        stations = self.frames.stations[["station_id", "station_name", "lat", "lng", "region_id"]]
        flows = (
            flows.merge(stations, left_on="start_station_id", right_on="station_id", how="left")
            .rename(columns={"station_name": "origin_name", "lat": "origin_lat", "lng": "origin_lng", "region_id": "origin_region_id"})
            .drop(columns=["station_id"])
            .merge(stations, left_on="end_station_id", right_on="station_id", how="left")
            .rename(columns={"station_name": "dest_name", "lat": "dest_lat", "lng": "dest_lng", "region_id": "dest_region_id"})
            .drop(columns=["station_id"])
        )
        return flows.to_dict(orient="records")

    def get_od_matrix(self, filters: FilterParams) -> dict:
        flows = pd.DataFrame(self.get_od_flows(filters))
        if flows.empty:
            return {"nodes": [], "links": []}
        nodes = sorted(set(flows["origin_name"]).union(flows["dest_name"]))
        links = [{"source": row["origin_name"], "target": row["dest_name"], "value": int(row["flow_count"])} for _, row in flows.iterrows()]
        return {"nodes": nodes, "links": links}

    def get_corridors(self, filters: FilterParams) -> list[dict]:
        flows = self.get_od_flows(filters)
        return [
            {
                "corridor": f'{row["origin_name"]} -> {row["dest_name"]}',
                "flow_count": row["flow_count"],
                "origin_region_id": row["origin_region_id"],
                "dest_region_id": row["dest_region_id"],
            }
            for row in flows
        ]

    def get_station_profile(self, station_id: str, filters: FilterParams) -> dict:
        if self.backend_mode == "duckdb":
            station = self._get_station(station_id)
            where_sql, params = self._build_trip_where_sql(filters)
            departures = self._duckdb_query(
                f"""
                select count(*) as depart_count, avg(duration_sec) as avg_duration_sec
                from trips_clean t
                {where_sql + (' and ' if where_sql else ' where ')} t.start_station_id = ?
                """,
                params + [station_id],
            ).iloc[0]
            arrivals = self._duckdb_query(
                f"""
                select count(*) as arrive_count
                from trips_clean t
                {where_sql + (' and ' if where_sql else ' where ')} t.end_station_id = ?
                """,
                params + [station_id],
            ).iloc[0]
            peak = self._duckdb_query(
                f"""
                select start_hour, count(*) as ride_count
                from trips_clean t
                {where_sql + (' and ' if where_sql else ' where ')} t.start_station_id = ?
                group by start_hour
                order by ride_count desc, start_hour asc
                limit 1
                """,
                params + [station_id],
            )
            depart_count = int(departures["depart_count"] or 0)
            arrive_count = int(arrivals["arrive_count"] or 0)
            return {
                "station": station,
                "depart_count": depart_count,
                "arrive_count": arrive_count,
                "net_outflow": depart_count - arrive_count,
                "avg_duration_sec": 0 if pd.isna(departures["avg_duration_sec"]) else round(float(departures["avg_duration_sec"]), 2),
                "peak_hour": None if peak.empty else int(peak.iloc[0]["start_hour"]),
            }
        df = self._apply_filters(filters)
        departures = df[df["start_station_id"] == station_id]
        arrivals = df[df["end_station_id"] == station_id]
        station = self._get_station(station_id)
        peak_hour = departures.groupby("start_hour")["trip_id"].count().reset_index(name="ride_count").sort_values("ride_count", ascending=False).head(1)
        return {
            "station": station,
            "depart_count": int(len(departures)),
            "arrive_count": int(len(arrivals)),
            "net_outflow": int(len(departures) - len(arrivals)),
            "avg_duration_sec": round(float(departures["duration_sec"].mean()), 2) if not departures.empty else 0,
            "peak_hour": None if peak_hour.empty else int(peak_hour.iloc[0]["start_hour"]),
        }

    def get_station_ranking(self, filters: FilterParams, metric: str = "ride_count") -> list[dict]:
        if self.backend_mode == "duckdb":
            metric = metric if metric in {"ride_count", "avg_duration_sec"} else "ride_count"
            where_sql, params = self._build_trip_where_sql(filters)
            sql = f"""
                select
                    s.station_id,
                    s.station_name,
                    s.region_name,
                    count(*) as ride_count,
                    round(avg(t.duration_sec), 2) as avg_duration_sec
                from trips_clean t
                left join station_dim s on t.start_station_id = s.station_id
                {where_sql}
                group by 1,2,3
                order by {metric} desc, s.station_name asc
                limit {int(filters.top_n)}
            """
            return self._duckdb_query(sql, params).to_dict(orient="records")
        df = self._apply_filters(filters)
        ranking = (
            df.groupby("start_station_id")
            .agg(ride_count=("trip_id", "count"), avg_duration_sec=("duration_sec", "mean"))
            .reset_index()
            .merge(self.frames.stations[["station_id", "station_name", "region_name"]], left_on="start_station_id", right_on="station_id")
            .sort_values(metric, ascending=False)
            .head(filters.top_n)
        )
        ranking["avg_duration_sec"] = ranking["avg_duration_sec"].round(2)
        return ranking[["station_id", "station_name", "region_name", "ride_count", "avg_duration_sec"]].to_dict(orient="records")

    def get_station_daily_profile(self, station_id: str, filters: FilterParams) -> list[dict]:
        if self.backend_mode == "duckdb":
            self._get_station(station_id)
            where_sql, params = self._build_trip_where_sql(filters)
            departures = self._duckdb_query(
                f"""
                select date(start_date) as start_date, count(*) as depart_count, round(avg(duration_sec), 2) as avg_duration_sec
                from trips_clean t
                {where_sql + (' and ' if where_sql else ' where ')} t.start_station_id = ?
                group by 1
                order by 1
                """,
                params + [station_id],
            )
            arrivals = self._duckdb_query(
                f"""
                select date(start_date) as start_date, count(*) as arrive_count
                from trips_clean t
                {where_sql + (' and ' if where_sql else ' where ')} t.end_station_id = ?
                group by 1
                order by 1
                """,
                params + [station_id],
            )
            merged = departures.merge(arrivals, on="start_date", how="outer").fillna(0)
            merged["net_outflow"] = merged["depart_count"] - merged["arrive_count"]
            merged["start_date"] = pd.to_datetime(merged["start_date"]).dt.strftime("%Y-%m-%d")
            return merged.to_dict(orient="records")
        self._get_station(station_id)
        df = self._apply_filters(filters)
        departures = (
            df[df["start_station_id"] == station_id]
            .groupby("start_date")
            .agg(depart_count=("trip_id", "count"), avg_duration_sec=("duration_sec", "mean"))
            .reset_index()
        )
        arrivals = df[df["end_station_id"] == station_id].groupby("start_date")["trip_id"].count().reset_index(name="arrive_count")
        merged = departures.merge(arrivals, on="start_date", how="outer").fillna(0)
        merged["net_outflow"] = merged["depart_count"] - merged["arrive_count"]
        merged["start_date"] = merged["start_date"].dt.strftime("%Y-%m-%d")
        merged["avg_duration_sec"] = merged["avg_duration_sec"].round(2)
        return merged.to_dict(orient="records")

    def get_realtime_summary(self) -> dict:
        df = self.frames.realtime.copy()
        snapshot_time = str(df["snapshot_time"].iloc[0]) if not df.empty else None
        alerts = df[(df["available_bikes"] <= 2) | (df["available_docks"] <= 2) | (df["status"] != "online")]
        return {
            "online_station_count": int((df["status"] == "online").sum()),
            "alert_station_count": int(len(alerts)),
            "total_available_bikes": int(df["available_bikes"].sum()),
            "total_available_docks": int(df["available_docks"].sum()),
            "snapshot_time": snapshot_time,
            "realtime_source": self.realtime_state.source,
            "fallback_in_use": self.realtime_state.fallback_in_use,
            "last_refresh_error": self.realtime_state.last_refresh_error,
        }

    def get_realtime_stations(self, region_id: str | None = None, status: str | None = None) -> list[dict]:
        stations = self.frames.stations.copy()
        join_key = "station_id"
        if self.realtime_state.source == "gbfs" and "gbfs_station_id" in stations.columns:
            report = self.realtime_state.validation_report or {}
            join_key = str(report.get("chosen_join_key", "station_id"))
        if join_key == "gbfs_station_id" and "gbfs_station_id" in stations.columns:
            realtime = self.frames.realtime.merge(stations, left_on="station_id", right_on="gbfs_station_id", how="left")
        else:
            realtime = self.frames.realtime.merge(stations, on="station_id", how="left")
        if "station_id_x" in realtime.columns:
            realtime = realtime.rename(columns={"station_id_x": "station_id"})
        if "station_id_y" in realtime.columns and "history_station_id" not in realtime.columns:
            realtime = realtime.rename(columns={"station_id_y": "history_station_id"})
        if region_id:
            realtime = realtime[realtime["region_id"] == region_id]
        if status:
            realtime = realtime[realtime["status"] == status]
        return realtime.to_dict(orient="records")

    def get_realtime_alerts(self, min_bikes: int, min_docks: int) -> list[dict]:
        realtime = pd.DataFrame(self.get_realtime_stations())
        alerts = realtime[
            (realtime["available_bikes"] <= min_bikes)
            | (realtime["available_docks"] <= min_docks)
            | (realtime["status"] != "online")
        ]
        return alerts.to_dict(orient="records")

    def get_station_options(self) -> list[dict]:
        return self.frames.stations[["station_id", "station_name", "region_id", "region_name"]].to_dict(orient="records")


repository = BikeDataRepository()
