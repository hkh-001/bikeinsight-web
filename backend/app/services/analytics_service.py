from __future__ import annotations

from app.api.schemas.common import FilterParams
from app.repositories.data_repository import repository


class AnalyticsService:
    def __init__(self) -> None:
        self.repo = repository

    @property
    def backend_mode(self) -> str:
        return self.repo.backend_mode

    def overview_summary(self, filters: FilterParams) -> dict:
        return self.repo.get_overview_summary(filters)

    def kpi_trend(self, filters: FilterParams) -> list[dict]:
        return self.repo.get_kpi_trend(filters)

    def hotspots(self, filters: FilterParams) -> list[dict]:
        return self.repo.get_hotspots(filters)

    def rides_series(self, filters: FilterParams) -> list[dict]:
        return self.repo.get_rides_series(filters)

    def peak_pattern(self, filters: FilterParams) -> list[dict]:
        return self.repo.get_peak_pattern(filters)

    def compare_windows(self, filters: FilterParams) -> dict:
        return self.repo.get_compare_windows(filters)

    def station_points(self, filters: FilterParams) -> list[dict]:
        return self.repo.get_station_points(filters)

    def heatmap(self, filters: FilterParams) -> list[dict]:
        return self.repo.get_heatmap(filters)

    def regions(self) -> list[dict]:
        return self.repo.get_regions()

    def od_flows(self, filters: FilterParams) -> list[dict]:
        return self.repo.get_od_flows(filters)

    def od_matrix(self, filters: FilterParams) -> dict:
        return self.repo.get_od_matrix(filters)

    def corridors(self, filters: FilterParams) -> list[dict]:
        return self.repo.get_corridors(filters)

    def station_profile(self, station_id: str, filters: FilterParams) -> dict:
        return self.repo.get_station_profile(station_id, filters)

    def station_ranking(self, filters: FilterParams, metric: str) -> list[dict]:
        return self.repo.get_station_ranking(filters, metric)

    def station_daily_profile(self, station_id: str, filters: FilterParams) -> list[dict]:
        return self.repo.get_station_daily_profile(station_id, filters)

    def realtime_summary(self) -> dict:
        return self.repo.get_realtime_summary()

    def realtime_stations(self, region_id: str | None, status: str | None) -> list[dict]:
        return self.repo.get_realtime_stations(region_id, status)

    def realtime_alerts(self, min_bikes: int, min_docks: int) -> list[dict]:
        return self.repo.get_realtime_alerts(min_bikes, min_docks)

    def refresh_realtime(self) -> dict:
        return self.repo.refresh_realtime()

    def station_options(self) -> list[dict]:
        return self.repo.get_station_options()

    def data_coverage(self) -> dict:
        return self.repo.get_data_coverage()


analytics_service = AnalyticsService()
