<template>
  <ViewState v-if="status !== 'success'" :status="status" :message="errorMessage" @retry="load" />
  <div v-else class="page-grid">
    <StationMap class="span-8" title="站点空间分布" :points="stations" />
    <div class="panel span-4">
      <h3>区域概览</h3>
      <el-table :data="regions" size="small">
        <el-table-column prop="region_name" label="区域" />
        <el-table-column prop="station_count" label="站点数" />
      </el-table>
    </div>
    <MetricBarChart class="span-12" title="站点热度强度" :points="heatmap" category-key="station_name" value-key="intensity" />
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
