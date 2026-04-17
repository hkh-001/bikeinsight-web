import apiClient from "./client";
import type { ApiEnvelope, DataCoverage, GlobalFilters } from "@/types/api";

function withFilters(filters: GlobalFilters): Record<string, string | number | string[]> {
  return {
    start_date: filters.start_date,
    end_date: filters.end_date,
    time_granularity: filters.time_granularity,
    region_ids: filters.region_ids,
    station_ids: filters.station_ids,
    user_type: filters.user_type ?? "",
    bike_type: filters.bike_type ?? "",
    top_n: filters.top_n,
  };
}

export const analyticsApi = {
  getOverviewSummary(filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Record<string, unknown>>>("/api/overview/summary", { params: withFilters(filters) });
  },
  getOverviewTrend(filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/overview/kpis-trend", { params: withFilters(filters) });
  },
  getHotspots(filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/overview/hotspots", { params: withFilters(filters) });
  },
  getRideSeries(filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/timeseries/rides", { params: withFilters(filters) });
  },
  getPeakPattern(filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/timeseries/peak-pattern", { params: withFilters(filters) });
  },
  getCompare(filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Record<string, unknown>>>("/api/timeseries/compare", { params: withFilters(filters) });
  },
  getStationPoints(filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/map/stations", { params: withFilters(filters) });
  },
  getHeatmap(filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/map/heatmap", { params: withFilters(filters) });
  },
  getRegions() {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/map/regions");
  },
  getStationOptions() {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/map/station-options");
  },
  getFlows(filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/od/flows", { params: withFilters(filters) });
  },
  getMatrix(filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Record<string, unknown>>>("/api/od/matrix", { params: withFilters(filters) });
  },
  getCorridors(filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/od/corridors", { params: withFilters(filters) });
  },
  getStationRanking(filters: GlobalFilters, metric = "ride_count") {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/station/ranking", {
      params: { ...withFilters(filters), metric },
    });
  },
  getStationProfile(stationId: string, filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Record<string, unknown>>>(`/api/station/profile/${stationId}`, { params: withFilters(filters) });
  },
  getStationDailyProfile(stationId: string, filters: GlobalFilters) {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/station/daily-profile", {
      params: { ...withFilters(filters), station_id: stationId },
    });
  },
  getRealtimeSummary() {
    return apiClient.get<ApiEnvelope<Record<string, unknown>>>("/api/realtime/summary");
  },
  getRealtimeStations(regionId?: string, status?: string) {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/realtime/stations", {
      params: { region_id: regionId, status },
    });
  },
  getRealtimeAlerts(minBikes = 2, minDocks = 2) {
    return apiClient.get<ApiEnvelope<Array<Record<string, unknown>>>>("/api/realtime/alerts", {
      params: { min_bikes: minBikes, min_docks: minDocks },
    });
  },
  refreshRealtime() {
    return apiClient.post<ApiEnvelope<Record<string, unknown>>>("/api/realtime/refresh");
  },
  getDataCoverage() {
    return apiClient.get<ApiEnvelope<DataCoverage>>("/api/system/data-coverage");
  },
};
