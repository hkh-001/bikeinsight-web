import { defineStore } from "pinia";

import { analyticsApi } from "@/api/analytics";
import type { DataCoverage, GlobalFilters } from "@/types/api";

const fallbackCoverage: DataCoverage = {
  history_start_date: "2024-09-01",
  history_end_date: "2024-09-30",
  default_start_date: "2024-09-01",
  default_end_date: "2024-09-30",
  history_label: "2024-09-01 to 2024-09-30",
};

const buildFilters = (coverage: DataCoverage): GlobalFilters => ({
  start_date: coverage.default_start_date ?? fallbackCoverage.default_start_date ?? "",
  end_date: coverage.default_end_date ?? fallbackCoverage.default_end_date ?? "",
  time_granularity: "day",
  region_ids: [],
  station_ids: [],
  user_type: undefined,
  bike_type: undefined,
  top_n: 8,
});

export const useFilterStore = defineStore("filters", {
  state: () => ({
    filters: buildFilters(fallbackCoverage),
    coverage: fallbackCoverage as DataCoverage,
    initialized: false,
  }),
  actions: {
    patchFilters(next: Partial<GlobalFilters>) {
      this.filters = { ...this.filters, ...next };
    },
    resetFilters() {
      this.filters = buildFilters(this.coverage);
    },
    async initializeFromCoverage() {
      if (this.initialized) return;
      try {
        const response = await analyticsApi.getDataCoverage();
        const coverage = response.data.data;
        this.coverage = {
          history_start_date: coverage.history_start_date ?? fallbackCoverage.history_start_date,
          history_end_date: coverage.history_end_date ?? fallbackCoverage.history_end_date,
          default_start_date: coverage.default_start_date ?? fallbackCoverage.default_start_date,
          default_end_date: coverage.default_end_date ?? fallbackCoverage.default_end_date,
          history_label: coverage.history_label ?? fallbackCoverage.history_label,
        };
      } catch {
        this.coverage = fallbackCoverage;
      } finally {
        this.filters = buildFilters(this.coverage);
        this.initialized = true;
      }
    },
  },
});
