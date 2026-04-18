<template>
  <ViewState v-if="status !== 'success'" :status="status" :message="errorMessage" @retry="load" />
  <div v-else class="page-grid dashboard-view">
    <KpiCard class="span-3" label="总骑行量" :value="summary.total_rides ?? '--'" hint="当前筛选范围内的历史骑行记录" />
    <KpiCard class="span-3" label="活跃站点数" :value="summary.active_station_count ?? '--'" hint="发生过骑行的站点数量" />
    <KpiCard class="span-3" label="平均时长（秒）" :value="summary.avg_duration_sec ?? '--'" hint="平均骑行时长" />
    <KpiCard class="span-3" label="高峰时段" :value="summary.peak_hour ?? '--'" hint="当前观测到的峰值小时" />

    <MetricLineChart class="span-8" title="骑行趋势" :points="trend" x-key="start_time" y-key="ride_count" />
    <StationMap class="span-4" title="热点站点分布" :points="hotspots" />

    <MetricBarChart class="span-7" title="热点站点排行" :points="hotspots" category-key="station_name" value-key="ride_count" />
    <div class="panel panel--table span-5 dashboard-table-card">
      <div class="dashboard-table-card__header">
        <div>
          <h3>热门起点站</h3>
          <p class="dashboard-table-card__meta">作为趋势和地图的辅助阅读入口</p>
        </div>
      </div>
      <el-table :data="summary.top_start_stations ?? []" size="small">
        <el-table-column prop="station_name" label="站点" />
        <el-table-column prop="ride_count" label="骑行量" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from "vue";

import { analyticsApi } from "@/api/analytics";
import KpiCard from "@/components/charts/KpiCard.vue";
import MetricBarChart from "@/components/charts/MetricBarChart.vue";
import MetricLineChart from "@/components/charts/MetricLineChart.vue";
import StationMap from "@/components/map/StationMap.vue";
import ViewState from "@/components/ViewState.vue";
import { useAiContextStore } from "@/stores/aiContext";
import { useFilterStore } from "@/stores/filters";
import type { ViewStatus } from "@/types/ui";
import { getErrorMessage } from "@/utils/request";

const store = useFilterStore();
const aiContext = useAiContextStore();
const summary = ref<Record<string, unknown>>({});
const trend = ref<Array<Record<string, unknown>>>([]);
const hotspots = ref<Array<Record<string, unknown>>>([]);
const status = ref<ViewStatus>("idle");
const errorMessage = ref("");

async function load() {
  status.value = "loading";
  errorMessage.value = "";
  try {
    const [summaryRes, trendRes, hotspotsRes] = await Promise.all([
      analyticsApi.getOverviewSummary(store.filters),
      analyticsApi.getOverviewTrend(store.filters),
      analyticsApi.getHotspots(store.filters),
    ]);
    summary.value = summaryRes.data.data;
    trend.value = trendRes.data.data;
    hotspots.value = hotspotsRes.data.data;
    aiContext.setContext({
      page: "dashboard",
      pageTitle: "总览 Dashboard",
      pageSummary: [
        `总骑行量：${summary.value.total_rides ?? 0}`,
        `活跃站点数：${summary.value.active_station_count ?? 0}`,
        `高峰时段：${summary.value.peak_hour ?? "N/A"}`,
      ],
      chartSummaries: [
        {
          chart_id: "ride_trend",
          chart_title: "骑行趋势",
          chart_type: "line",
          summary: `当前总览页趋势图包含 ${trend.value.length} 个数据点。`,
          highlights: trend.value.slice(-3),
        },
        {
          chart_id: "hotspot_stations",
          chart_title: "热点站点分布",
          chart_type: "map",
          summary: `当前热点站点数量：${hotspots.value.length}`,
          highlights: hotspots.value.slice(0, 5),
        },
      ],
      priorityEntities: hotspots.value.slice(0, 5),
    });
    status.value = Number(summary.value.total_rides ?? 0) > 0 ? "success" : "empty";
  } catch (error) {
    status.value = "error";
    errorMessage.value = getErrorMessage(error);
  }
}

onMounted(load);
watch(() => store.filters, load, { deep: true });
</script>

<style scoped>
.dashboard-view {
  align-items: stretch;
}

.dashboard-table-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.dashboard-table-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.dashboard-table-card__header h3 {
  margin: 0;
}

.dashboard-table-card__meta {
  margin: 6px 0 0;
  color: var(--muted);
  font-size: var(--text-xs);
}
</style>
