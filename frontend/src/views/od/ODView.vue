<template>
  <ViewState v-if="status !== 'success'" :status="status" :message="errorMessage" @retry="load" />
  <div v-else class="page-grid od-view">
    <StationMap
      class="span-8"
      title="OD 主要流向"
      :flows="flows"
      tone="primary"
      subtitle="先看主流向的空间骨架，再结合右侧走廊摘要和下方矩阵细节理解结构"
      :meta="`${flows.length} flows`"
      :map-height="380"
    />

    <div class="panel panel--table span-4 od-side-card">
      <div class="table-head">
        <div class="table-head__main">
          <h3>主要走廊</h3>
          <p class="table-subtitle">作为主流向图的结构化摘要，用于快速定位最重要的通行走廊</p>
        </div>
        <p class="table-meta">{{ corridors.length }} corridors</p>
      </div>

      <el-table :data="corridors" size="small">
        <el-table-column prop="corridor" label="走廊" min-width="180" />
        <el-table-column prop="flow_count" label="流量" width="96" />
      </el-table>
    </div>

    <div class="panel panel--table span-12 od-matrix-card">
      <div class="table-head">
        <div class="table-head__main">
          <h3>OD 矩阵连线</h3>
          <p class="table-subtitle">作为第二层解释区，进一步展开主流向图背后的起终点连接细节</p>
        </div>
        <p class="table-meta">{{ matrixCount }} links</p>
      </div>

      <el-table :data="matrix.links ?? []" size="small">
        <el-table-column prop="source" label="起点" />
        <el-table-column prop="target" label="终点" />
        <el-table-column prop="value" label="数值" width="96" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";

import { analyticsApi } from "@/api/analytics";
import StationMap from "@/components/map/StationMap.vue";
import ViewState from "@/components/ViewState.vue";
import { useAiContextStore } from "@/stores/aiContext";
import { useFilterStore } from "@/stores/filters";
import type { ViewStatus } from "@/types/ui";
import { getErrorMessage } from "@/utils/request";

const store = useFilterStore();
const aiContext = useAiContextStore();
const flows = ref<Array<Record<string, unknown>>>([]);
const corridors = ref<Array<Record<string, unknown>>>([]);
const matrix = ref<Record<string, any>>({});
const status = ref<ViewStatus>("idle");
const errorMessage = ref("");

const matrixCount = computed(() => Array.isArray(matrix.value.links) ? matrix.value.links.length : 0);

function syncAiContext() {
  const topCorridors = corridors.value.slice(0, 3);
  const topCorridor = topCorridors[0];
  const topPair = Array.isArray(matrix.value.links) ? matrix.value.links[0] : undefined;

  aiContext.setContext({
    page: "od",
    pageTitle: "OD Flow Analysis",
    pageSummary: [
      `Current OD view shows ${flows.value.length} major flows and ${corridors.value.length} corridor summaries under the active filter.`,
      topCorridor
        ? `The strongest corridor is ${String(topCorridor.corridor)} with flow count ${String(topCorridor.flow_count)}.`
        : "No corridor summary is available in the current filter.",
      topPair
        ? `The strongest OD relationship links ${String(topPair.source)} to ${String(topPair.target)} with value ${String(topPair.value)}.`
        : "No OD matrix links are available in the current filter.",
    ],
    chartSummaries: [
      {
        chart_id: "od_main_flow",
        chart_title: "OD Main Flow",
        chart_type: "map",
        summary: topCorridor
          ? `The primary OD flow map is led by corridor ${String(topCorridor.corridor)} with flow count ${String(topCorridor.flow_count)}.`
          : `The primary OD flow map covers ${flows.value.length} flows in the current filter.`,
        highlights: topCorridors,
      },
      {
        chart_id: "od_matrix_links",
        chart_title: "OD Matrix Links",
        chart_type: "table",
        summary: topPair
          ? `The auxiliary OD matrix highlights ${String(topPair.source)} to ${String(topPair.target)} as the strongest visible relationship.`
          : `The auxiliary OD matrix covers ${matrixCount.value} visible links.`,
        highlights: Array.isArray(matrix.value.links) ? matrix.value.links.slice(0, 3) : [],
      },
    ],
    priorityEntities: topCorridors.map((item) => ({
      corridor: item.corridor,
      flow_count: item.flow_count,
    })),
    pageMetrics: {
      flow_count: flows.value.length,
      corridor_count: corridors.value.length,
      matrix_pair_count: matrixCount.value,
    },
    selectedEntity: null,
  });
}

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
    syncAiContext();
    status.value = flows.value.length > 0 ? "success" : "empty";
  } catch (error) {
    status.value = "error";
    errorMessage.value = getErrorMessage(error);
  }
}

onMounted(load);
watch(() => store.filters, load, { deep: true });
</script>

<style scoped>
.od-view {
  align-items: stretch;
}

.od-side-card,
.od-matrix-card {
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
  .od-side-card {
    grid-column: span 12;
  }
}
</style>
