<template>
  <ViewState v-if="status !== 'success'" :status="status" :message="errorMessage" @retry="load" />
  <div v-else class="page-grid">
    <MetricLineChart class="span-8" title="骑行量趋势" :points="series" x-key="start_time" y-key="ride_count" />
    <div class="panel span-4">
      <h3>时间窗口对比</h3>
      <el-descriptions :column="1" border>
        <el-descriptions-item label="当前窗口">{{ compare.current ?? "--" }}</el-descriptions-item>
        <el-descriptions-item label="上一窗口">{{ compare.previous ?? "--" }}</el-descriptions-item>
        <el-descriptions-item label="变化率">{{ compare.change_rate ?? "--" }}</el-descriptions-item>
      </el-descriptions>
    </div>
    <MetricBarChart class="span-12" title="分时高峰模式" :points="peakPattern" category-key="start_hour" value-key="ride_count" />
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from "vue";

import { analyticsApi } from "@/api/analytics";
import MetricBarChart from "@/components/charts/MetricBarChart.vue";
import MetricLineChart from "@/components/charts/MetricLineChart.vue";
import ViewState from "@/components/ViewState.vue";
import { useAiContextStore } from "@/stores/aiContext";
import { useFilterStore } from "@/stores/filters";
import type { ViewStatus } from "@/types/ui";
import { getErrorMessage } from "@/utils/request";

const store = useFilterStore();
const aiContext = useAiContextStore();
const series = ref<Array<Record<string, unknown>>>([]);
const peakPattern = ref<Array<Record<string, unknown>>>([]);
const compare = ref<Record<string, unknown>>({});
const status = ref<ViewStatus>("idle");
const errorMessage = ref("");

async function load() {
  status.value = "loading";
  errorMessage.value = "";
  try {
    const [seriesRes, peakRes, compareRes] = await Promise.all([
      analyticsApi.getRideSeries(store.filters),
      analyticsApi.getPeakPattern(store.filters),
      analyticsApi.getCompare(store.filters),
    ]);
    series.value = seriesRes.data.data;
    peakPattern.value = peakRes.data.data;
    compare.value = compareRes.data.data;
    aiContext.setContext({
      page: "timeseries",
      pageTitle: "时序分析",
      pageSummary: [
        `当前窗口：${compare.value.current ?? 0}`,
        `上一窗口：${compare.value.previous ?? 0}`,
        `变化率：${compare.value.change_rate ?? 0}`,
      ],
      chartSummaries: [
        {
          chart_id: "ride_volume",
          chart_title: "骑行量趋势",
          chart_type: "line",
          summary: `时序图包含 ${series.value.length} 个数据点。`,
          highlights: series.value.slice(-3),
        },
        {
          chart_id: "peak_pattern",
          chart_title: "分时高峰模式",
          chart_type: "bar",
          summary: `高峰模式图包含 ${peakPattern.value.length} 个分桶。`,
          highlights: [...peakPattern.value].sort((a, b) => Number(b.ride_count ?? 0) - Number(a.ride_count ?? 0)).slice(0, 3),
        },
      ],
      priorityEntities: [
        compare.value,
        ...series.value.slice(-2),
        ...[...peakPattern.value].sort((a, b) => Number(b.ride_count ?? 0) - Number(a.ride_count ?? 0)).slice(0, 3),
      ],
    });
    status.value = series.value.length > 0 ? "success" : "empty";
  } catch (error) {
    status.value = "error";
    errorMessage.value = getErrorMessage(error);
  }
}

onMounted(load);
watch(() => store.filters, load, { deep: true });
</script>
