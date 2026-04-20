<template>
  <ViewState v-if="status !== 'success'" :status="status" :message="errorMessage" @retry="load" />
  <div v-else class="page-grid station-view">
    <div class="panel panel--table span-4 ranking-card">
      <div class="table-head">
        <div class="table-head__main">
          <h3>Station Ranking</h3>
          <p class="table-subtitle">Select a station from the ranking list, then review its profile summary and daily trend.</p>
        </div>
        <p class="table-meta">{{ ranking.length }} stations</p>
      </div>

      <el-table :data="ranking" size="small" highlight-current-row @row-click="selectStation">
        <el-table-column prop="station_name" label="Station" min-width="180" />
        <el-table-column prop="ride_count" label="Rides" width="96" />
      </el-table>
    </div>

    <div class="panel panel--subtle span-8 profile-card">
      <div class="profile-card__header">
        <div class="profile-card__title">
          <h3>Station Profile</h3>
          <p class="profile-card__subtitle">Use the current station profile to understand its core activity pattern and operating characteristics.</p>
        </div>
        <p class="profile-card__meta">{{ profile.station?.station_name ?? "--" }}</p>
      </div>

      <div class="profile-card__grid">
        <div class="profile-stat profile-stat--identity">
          <p class="profile-stat__label">Station</p>
          <p class="profile-stat__value">{{ profile.station?.station_name ?? "--" }}</p>
          <p class="profile-stat__note">Region {{ profile.station?.region_name ?? "--" }}</p>
        </div>

        <div class="profile-stat">
          <p class="profile-stat__label">Departures</p>
          <p class="profile-stat__value">{{ profile.depart_count ?? "--" }}</p>
        </div>

        <div class="profile-stat">
          <p class="profile-stat__label">Arrivals</p>
          <p class="profile-stat__value">{{ profile.arrive_count ?? "--" }}</p>
        </div>

        <div class="profile-stat">
          <p class="profile-stat__label">Net Outflow</p>
          <p class="profile-stat__value">{{ profile.net_outflow ?? "--" }}</p>
        </div>

        <div class="profile-stat">
          <p class="profile-stat__label">Peak Hour</p>
          <p class="profile-stat__value">{{ profile.peak_hour ?? "--" }}</p>
        </div>
      </div>
    </div>

    <MetricLineChart
      class="span-12"
      title="Daily Profile Trend"
      :points="dailyProfile"
      x-key="start_date"
      y-key="depart_count"
      color="#ef4444"
      tone="secondary"
      subtitle="Use the daily profile trend as the final interpretation layer for the current station."
      :meta="`${dailyProfile.length} points`"
      :chart-height="300"
    />
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from "vue";

import { analyticsApi } from "@/api/analytics";
import MetricLineChart from "@/components/charts/MetricLineChart.vue";
import ViewState from "@/components/ViewState.vue";
import { useAiContextStore } from "@/stores/aiContext";
import { useFilterStore } from "@/stores/filters";
import type { ViewStatus } from "@/types/ui";
import { getErrorMessage } from "@/utils/request";

const store = useFilterStore();
const aiContext = useAiContextStore();
const ranking = ref<Array<Record<string, any>>>([]);
const profile = ref<Record<string, any>>({});
const dailyProfile = ref<Array<Record<string, unknown>>>([]);
const selectedStationId = ref("");
const status = ref<ViewStatus>("idle");
const errorMessage = ref("");

async function loadRanking() {
  const response = await analyticsApi.getStationRanking(store.filters);
  ranking.value = response.data.data;
  if (ranking.value.length && !selectedStationId.value) {
    selectedStationId.value = ranking.value[0].station_id;
  }
}

function syncAiContext() {
  const station = profile.value.station ?? {};
  aiContext.setContext({
    page: "station",
    pageTitle: "Station Profile",
    pageSummary: [
      `Station ${station.station_name ?? "--"}`,
      `Departures ${profile.value.depart_count ?? 0}; arrivals ${profile.value.arrive_count ?? 0}`,
      `Net outflow ${profile.value.net_outflow ?? 0}; peak hour ${profile.value.peak_hour ?? "--"}`,
    ],
    chartSummaries: [
      {
        chart_id: "station_daily_profile",
        chart_title: "Station Daily Profile",
        chart_type: "line",
        summary: `Station daily profile contains ${dailyProfile.value.length} points and peaks around hour ${profile.value.peak_hour ?? "--"}.`,
        highlights: dailyProfile.value.slice(-3),
      },
    ],
    priorityEntities: [
      {
        station_id: selectedStationId.value,
        station_name: station.station_name,
        region_name: station.region_name,
        depart_count: profile.value.depart_count,
        arrive_count: profile.value.arrive_count,
        net_outflow: profile.value.net_outflow,
        peak_hour: profile.value.peak_hour,
      },
    ],
    pageMetrics: {
      station_name: station.station_name,
      depart_count: profile.value.depart_count,
      arrive_count: profile.value.arrive_count,
      net_outflow: profile.value.net_outflow,
      peak_hour: profile.value.peak_hour,
    },
    selectedEntity: {
      station_id: selectedStationId.value,
      station_name: station.station_name,
    },
  });
}

async function loadDetails() {
  const [profileRes, dailyRes] = await Promise.all([
    analyticsApi.getStationProfile(selectedStationId.value, store.filters),
    analyticsApi.getStationDailyProfile(selectedStationId.value, store.filters),
  ]);
  profile.value = profileRes.data.data;
  dailyProfile.value = dailyRes.data.data;
  syncAiContext();
}

function selectStation(row: Record<string, any>) {
  selectedStationId.value = row.station_id;
  void loadDetails();
}

async function load() {
  status.value = "loading";
  errorMessage.value = "";
  try {
    await loadRanking();
    if (!ranking.value.length) {
      profile.value = {};
      dailyProfile.value = [];
      status.value = "empty";
      return;
    }
    selectedStationId.value = ranking.value[0].station_id;
    await loadDetails();
    status.value = "success";
  } catch (error) {
    status.value = "error";
    errorMessage.value = getErrorMessage(error);
  }
}

onMounted(load);
watch(() => store.filters, load, { deep: true });
</script>

<style scoped>
.station-view {
  align-items: stretch;
}

.ranking-card,
.profile-card {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.table-head,
.profile-card__header {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.table-head__main h3,
.table-meta,
.profile-card__title h3,
.profile-card__meta,
.profile-stat__label,
.profile-stat__value,
.profile-stat__note {
  margin: 0;
}

.table-subtitle,
.table-meta,
.profile-card__subtitle,
.profile-card__meta,
.profile-stat__label,
.profile-stat__note {
  color: var(--muted);
}

.table-subtitle,
.profile-card__subtitle {
  margin: 6px 0 0;
  font-size: var(--text-xs);
  line-height: 1.6;
}

.table-meta,
.profile-card__meta,
.profile-stat__label,
.profile-stat__note {
  font-size: var(--text-xs);
}

.profile-card__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.profile-stat {
  padding: 14px;
  border-radius: var(--radius-md);
  border: 1px solid rgba(15, 23, 42, 0.08);
  background: rgba(255, 255, 255, 0.86);
}

.profile-stat--identity {
  grid-column: span 2;
}

.profile-stat__value {
  margin-top: 8px;
  color: var(--text);
  font-size: clamp(22px, 1.8vw, 28px);
  font-weight: 700;
  line-height: 1.12;
}

.profile-stat__note {
  margin-top: 8px;
}

@media (max-width: 1024px) {
  .ranking-card,
  .profile-card {
    grid-column: span 12;
  }
}

@media (max-width: 768px) {
  .profile-card__grid {
    grid-template-columns: 1fr;
  }

  .profile-stat--identity {
    grid-column: span 1;
  }
}
</style>
