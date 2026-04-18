<template>
  <ViewState v-if="status !== 'success'" :status="status" :message="errorMessage" @retry="load" />
  <div v-else class="page-grid realtime-view">
    <div class="notice panel panel--subtle span-12">
      <strong>实时数据为当前快照，不受历史日期筛选影响。</strong>
      <span> 历史筛选器仅对分析类页面生效。</span>
    </div>

    <KpiCard class="span-3" label="在线站点数" :value="summary.online_station_count ?? '--'" hint="状态为 online 的站点" />
    <KpiCard class="span-3" label="告警站点数" :value="summary.alert_station_count ?? '--'" hint="低车量、低空位或离线站点" />
    <KpiCard class="span-3" label="可借车辆数" :value="summary.total_available_bikes ?? '--'" hint="当前系统可借车辆库存" />

    <div class="panel panel--kpi kpi-card snapshot-card span-3">
      <div class="snapshot-card__head">
        <p class="snapshot-card__label">快照时间</p>
        <span class="snapshot-card__source">{{ snapshotHint }}</span>
      </div>
      <div class="snapshot-date">{{ formattedSnapshot.date }}</div>
      <div class="snapshot-time">{{ formattedSnapshot.time }}</div>
      <small class="snapshot-card__hint">{{ summary.realtime_source ?? "unknown" }}</small>
    </div>

    <StationMap
      class="span-9"
      title="实时站点状态"
      :points="stations"
      metric-key="available_bikes"
      metric-label="可借车辆数"
    />

    <div class="panel panel--table span-3 realtime-table-card">
      <div class="table-head">
        <div class="table-head__main">
          <div>
            <h3>{{ showAllStations ? "全部站点" : "重点站点" }}</h3>
            <p class="table-subtitle">
              {{ showAllStations ? `当前显示全部 ${sortedStations.length} 个站点` : `当前显示前 ${displayedStations.length} 个重点站点与有效告警` }}
            </p>
          </div>
          <div class="actions">
            <el-button @click="refresh">刷新</el-button>
            <el-button plain @click="toggleStationView">
              {{ showAllStations ? "收起" : "查看全部站点" }}
            </el-button>
          </div>
        </div>

        <div class="meta-line">
          <span>数据源：{{ summary.realtime_source ?? "unknown" }}</span>
          <span v-if="summary.fallback_in_use">当前使用最近一次成功快照</span>
        </div>
      </div>

      <div v-if="refreshMessage" class="refresh-message">{{ refreshMessage }}</div>

      <el-table :data="displayedStations" size="small" max-height="420">
        <el-table-column prop="station_name" label="站点" min-width="170" />
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <span :class="['status-pill', `status-${row.status}`]">{{ row.status }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="available_bikes" label="车辆" width="80" />
        <el-table-column prop="available_docks" label="空位" width="80" />
        <el-table-column label="优先级" width="90">
          <template #default="{ row }">
            {{ priorityLabel(row) }}
          </template>
        </el-table-column>
      </el-table>

      <div v-if="!showAllStations && hiddenLowValueCount > 0" class="table-footer">
        <span>默认隐藏了 {{ hiddenLowValueCount }} 个低价值的离线空站点。</span>
        <el-button link type="primary" @click="showAllStations = true">查看全部站点</el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";

import { analyticsApi } from "@/api/analytics";
import KpiCard from "@/components/charts/KpiCard.vue";
import StationMap from "@/components/map/StationMap.vue";
import ViewState from "@/components/ViewState.vue";
import { useAiContextStore } from "@/stores/aiContext";
import type { ViewStatus } from "@/types/ui";
import { getErrorMessage } from "@/utils/request";

type StationRecord = Record<string, any>;

const PRIORITY_LIMIT = 12;

const aiContext = useAiContextStore();
const summary = ref<Record<string, any>>({});
const stations = ref<Array<StationRecord>>([]);
const status = ref<ViewStatus>("idle");
const errorMessage = ref("");
const refreshMessage = ref("");
const showAllStations = ref(false);
let timer: number | undefined;

const snapshotHint = computed(() => {
  const source = summary.value.realtime_source ?? "unknown";
  return source === "gbfs" ? "最新官方 GBFS 快照" : "Fallback 快照";
});

const formattedSnapshot = computed(() => {
  const raw = String(summary.value.snapshot_time ?? "").trim();
  if (!raw || raw === "--") {
    return { date: "--", time: "--" };
  }
  const date = new Date(raw);
  if (Number.isNaN(date.getTime())) {
    return { date: raw, time: "" };
  }
  return {
    date: date.toISOString().slice(0, 10),
    time: `${date.toISOString().slice(11, 19)} UTC`,
  };
});

function isOfflineEmptyStation(station: StationRecord) {
  return station.status === "offline" && Number(station.available_bikes ?? 0) === 0 && Number(station.available_docks ?? 0) === 0;
}

function isAlertStation(station: StationRecord) {
  return station.status !== "online" || Number(station.available_bikes ?? 0) <= 2 || Number(station.available_docks ?? 0) <= 2;
}

function hasUsefulRealtimeData(station: StationRecord) {
  return station.status !== "offline" || Number(station.available_bikes ?? 0) > 0 || Number(station.available_docks ?? 0) > 0;
}

function stationPriorityScore(station: StationRecord) {
  const bikes = Number(station.available_bikes ?? 0);
  const docks = Number(station.available_docks ?? 0);
  const offlineEmpty = isOfflineEmptyStation(station);
  const alert = isAlertStation(station);
  const useful = hasUsefulRealtimeData(station);

  if (station.status === "degraded") return 5000 + (alert ? 300 : 0) - bikes - docks;
  if (station.status === "offline" && !offlineEmpty) return 4500 - bikes - docks;
  if (alert && station.status === "online") return 4000 - bikes - docks;
  if (useful) return 2500 - bikes - docks;
  return 0;
}

function priorityLabel(station: StationRecord) {
  if (station.status === "degraded") return "高";
  if (station.status === "offline" && !isOfflineEmptyStation(station)) return "高";
  if (isAlertStation(station)) return "中";
  if (hasUsefulRealtimeData(station)) return "正常";
  return "低";
}

const sortedStations = computed(() =>
  [...stations.value].sort((left, right) => {
    const scoreGap = stationPriorityScore(right) - stationPriorityScore(left);
    if (scoreGap !== 0) return scoreGap;

    const leftOfflineEmpty = isOfflineEmptyStation(left) ? 1 : 0;
    const rightOfflineEmpty = isOfflineEmptyStation(right) ? 1 : 0;
    if (leftOfflineEmpty !== rightOfflineEmpty) return leftOfflineEmpty - rightOfflineEmpty;

    const leftBikes = Number(left.available_bikes ?? 0);
    const rightBikes = Number(right.available_bikes ?? 0);
    if (leftBikes !== rightBikes) return leftBikes - rightBikes;

    const leftDocks = Number(left.available_docks ?? 0);
    const rightDocks = Number(right.available_docks ?? 0);
    if (leftDocks !== rightDocks) return leftDocks - rightDocks;

    return String(left.station_name ?? "").localeCompare(String(right.station_name ?? ""));
  }),
);

const priorityStations = computed(() => {
  const preferred = sortedStations.value.filter((station) => !isOfflineEmptyStation(station) && (isAlertStation(station) || hasUsefulRealtimeData(station)));
  return preferred.slice(0, PRIORITY_LIMIT);
});

const displayedStations = computed(() => (showAllStations.value ? sortedStations.value : priorityStations.value));

const hiddenLowValueCount = computed(() => {
  if (showAllStations.value) return 0;
  return Math.max(sortedStations.value.length - displayedStations.value.length, 0);
});

async function load() {
  status.value = "loading";
  errorMessage.value = "";
  try {
    const [summaryRes, stationsRes] = await Promise.all([analyticsApi.getRealtimeSummary(), analyticsApi.getRealtimeStations()]);
    summary.value = summaryRes.data.data;
    stations.value = stationsRes.data.data;
    aiContext.setContext({
      page: "realtime",
      pageTitle: "实时监控",
      pageSummary: [
        `在线站点数：${summary.value.online_station_count ?? 0}`,
        `告警站点数：${summary.value.alert_station_count ?? 0}`,
        `快照时间：${summary.value.snapshot_time ?? "N/A"}`,
      ],
      chartSummaries: [
        {
          chart_id: "realtime_station_status",
          chart_title: "实时站点状态",
          chart_type: "map",
          summary: `实时站点地图包含 ${stations.value.length} 个站点。`,
          highlights: stations.value.slice(0, 5),
        },
      ],
      priorityEntities: sortedStations.value.slice(0, 6),
    });
    status.value = stations.value.length > 0 ? "success" : "empty";
  } catch (error) {
    status.value = "error";
    errorMessage.value = getErrorMessage(error);
  }
}

async function refresh() {
  try {
    const response = await analyticsApi.refreshRealtime();
    const payload = response.data.data;
    refreshMessage.value = String(payload.message ?? payload.status ?? "");
  } catch (error) {
    refreshMessage.value = getErrorMessage(error);
  } finally {
    await load();
  }
}

function toggleStationView() {
  showAllStations.value = !showAllStations.value;
}

onMounted(async () => {
  await load();
  timer = window.setInterval(load, 20000);
});

onUnmounted(() => {
  if (timer) window.clearInterval(timer);
});
</script>

<style scoped>
.realtime-view {
  align-items: stretch;
}

.notice {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 16px;
  border-radius: var(--radius-md);
  background: linear-gradient(180deg, #ecfeff, #f0fdfa);
  color: #155e75;
}

.snapshot-card {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.snapshot-card__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.snapshot-card__label {
  margin: 0;
  color: var(--muted);
  font-size: var(--text-xs);
  letter-spacing: 0.04em;
}

.snapshot-card__source {
  color: var(--primary);
  font-size: var(--text-xs);
  text-align: right;
}

.snapshot-card__hint {
  color: var(--text-soft);
}

.snapshot-date {
  font-size: 15px;
  font-weight: 700;
  color: var(--text-soft);
  letter-spacing: 0.04em;
}

.snapshot-time {
  font-size: clamp(28px, 3vw, 36px);
  font-weight: 700;
  line-height: 1.05;
  color: var(--text);
  word-break: break-word;
}

.realtime-table-card {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.table-head {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.table-head__main {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 10px;
}

.table-head h3 {
  margin: 0;
}

.table-subtitle {
  margin: 6px 0 0;
  color: var(--muted);
  font-size: var(--text-xs);
}

.actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.meta-line {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  color: var(--muted);
  font-size: var(--text-sm);
}

.refresh-message {
  color: var(--primary);
  font-size: var(--text-sm);
}

.table-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  color: var(--muted);
  font-size: var(--text-sm);
}

.status-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 68px;
  padding: 4px 8px;
  border-radius: var(--radius-pill);
  font-size: var(--text-xs);
  text-transform: capitalize;
}

.status-online {
  background: #dcfce7;
  color: #166534;
}

.status-degraded {
  background: #fef3c7;
  color: #92400e;
}

.status-offline {
  background: #e2e8f0;
  color: #475569;
}

@media (max-width: 1024px) {
  .table-head__main {
    align-items: stretch;
  }

  .actions {
    width: 100%;
  }
}

@media (max-width: 768px) {
  .notice {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
