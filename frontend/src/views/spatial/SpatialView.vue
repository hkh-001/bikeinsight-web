<template>
  <ViewState v-if="status !== 'success'" :status="status" :message="errorMessage" @retry="load" />
  <div v-else class="page-grid spatial-view">
    <StationMap
      class="span-8"
      title="站点空间分布"
      :points="stations"
      tone="primary"
      subtitle="先看站点在空间上的整体分布，再结合区域概览与热度强度理解热点结构"
      :meta="`${stations.length} stations`"
      :map-height="372"
    />

    <div class="panel panel--table span-4 spatial-side-card">
      <div class="table-head">
        <div class="table-head__main">
          <h3>区域概览</h3>
          <p class="table-subtitle">作为地图的辅助索引，帮助识别不同区域的站点覆盖情况</p>
        </div>
        <p class="table-meta">{{ regions.length }} regions</p>
      </div>

      <el-table :data="regions" size="small">
        <el-table-column prop="region_name" label="区域" />
        <el-table-column prop="station_count" label="站点数" width="108" />
      </el-table>
    </div>

    <MetricBarChart
      class="span-12"
      title="站点热度强度"
      :points="heatmap"
      category-key="station_name"
      value-key="intensity"
      tone="secondary"
      density="compact"
      subtitle="作为第二层解释区，用于表达哪些站点在当前筛选下更集中地承载热度"
      :meta="`${heatmap.length} categories`"
      :chart-height="280"
    />
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from "vue";

import { analyticsApi } from "@/api/analytics";
import MetricBarChart from "@/components/charts/MetricBarChart.vue";
import StationMap from "@/components/map/StationMap.vue";
import ViewState from "@/components/ViewState.vue";
import { useFilterStore } from "@/stores/filters";
import type { ViewStatus } from "@/types/ui";
import { getErrorMessage } from "@/utils/request";

const store = useFilterStore();
const stations = ref<Array<Record<string, unknown>>>([]);
const heatmap = ref<Array<Record<string, unknown>>>([]);
const regions = ref<Array<Record<string, unknown>>>([]);
const status = ref<ViewStatus>("idle");
const errorMessage = ref("");

async function load() {
  status.value = "loading";
  errorMessage.value = "";
  try {
    const [stationsRes, heatmapRes, regionsRes] = await Promise.all([
      analyticsApi.getStationPoints(store.filters),
      analyticsApi.getHeatmap(store.filters),
      analyticsApi.getRegions(),
    ]);
    stations.value = stationsRes.data.data;
    heatmap.value = heatmapRes.data.data;
    regions.value = regionsRes.data.data;
    status.value = stations.value.length > 0 ? "success" : "empty";
  } catch (error) {
    status.value = "error";
    errorMessage.value = getErrorMessage(error);
  }
}

onMounted(load);
watch(() => store.filters, load, { deep: true });
</script>

<style scoped>
.spatial-view {
  align-items: stretch;
}

.spatial-side-card {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.table-head {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.table-head__main h3,
.table-meta {
  margin: 0;
}

.table-subtitle,
.table-meta {
  color: var(--muted);
}

.table-subtitle {
  margin: 6px 0 0;
  font-size: var(--text-xs);
  line-height: 1.6;
}

.table-meta {
  font-size: var(--text-xs);
}

@media (max-width: 1024px) {
  .spatial-side-card {
    grid-column: span 12;
  }
}
</style>
