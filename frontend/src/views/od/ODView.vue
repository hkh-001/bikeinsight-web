<template>
  <ViewState v-if="status !== 'success'" :status="status" :message="errorMessage" @retry="load" />
  <div v-else class="page-grid">
    <StationMap class="span-8" title="OD 主要流向" :flows="flows" />
    <div class="panel span-4">
      <h3>主要走廊</h3>
      <el-table :data="corridors" size="small">
        <el-table-column prop="corridor" label="走廊" />
        <el-table-column prop="flow_count" label="流量" />
      </el-table>
    </div>
    <div class="panel span-12">
      <h3>OD 矩阵连线</h3>
      <el-table :data="matrix.links ?? []" size="small">
        <el-table-column prop="source" label="起点" />
        <el-table-column prop="target" label="终点" />
        <el-table-column prop="value" label="数值" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from "vue";

import { analyticsApi } from "@/api/analytics";
import StationMap from "@/components/map/StationMap.vue";
import ViewState from "@/components/ViewState.vue";
import { useFilterStore } from "@/stores/filters";
import type { ViewStatus } from "@/types/ui";
import { getErrorMessage } from "@/utils/request";

const store = useFilterStore();
const flows = ref<Array<Record<string, unknown>>>([]);
const corridors = ref<Array<Record<string, unknown>>>([]);
const matrix = ref<Record<string, any>>({});
const status = ref<ViewStatus>("idle");
const errorMessage = ref("");

async function load() {
  status.value = "loading";
  errorMessage.value = "";
  try {
    const [flowsRes, corridorRes, matrixRes] = await Promise.all([
      analyticsApi.getFlows(store.filters),
      analyticsApi.getCorridors(store.filters),
      analyticsApi.getMatrix(store.filters),
    ]);
    flows.value = flowsRes.data.data;
    corridors.value = corridorRes.data.data;
    matrix.value = matrixRes.data.data;
    status.value = flows.value.length > 0 ? "success" : "empty";
  } catch (error) {
    status.value = "error";
    errorMessage.value = getErrorMessage(error);
  }
}

onMounted(load);
watch(() => store.filters, load, { deep: true });
</script>
