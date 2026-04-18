<template>
  <ViewState v-if="status !== 'success'" :status="status" :message="errorMessage" @retry="load" />
  <div v-else class="page-grid timeseries-view">
    <MetricLineChart
      class="span-8"
      title="骑行量趋势"
      :points="series"
      x-key="start_time"
      y-key="ride_count"
      tone="primary"
      subtitle="先看整体曲线，再结合分时模式和窗口对比解读"
      :meta="`${series.length} points`"
      :chart-height="360"
    />

    <div class="panel panel--subtle span-4 compare-card">
      <div class="compare-card__header">
        <div>
          <h3>时间窗口对比</h3>
          <p class="compare-card__meta">用于辅助判断当前窗口的即时变化和历史对比</p>
        </div>
      </div>

      <div class="compare-card__stack">
        <div v-for="item in compareItems" :key="item.label" class="compare-stat">
          <p class="compare-stat__label">{{ item.label }}</p>
          <p class="compare-stat__value">{{ item.value }}</p>
        </div>
      </div>

      <p class="compare-card__hint">
        先看当前与上一窗口，再结合下方高峰模式判断变化是否来自特定时段。
      </p>
    </div>

    <MetricBarChart
      class="span-12"
      title="分时高峰模式"
      :points="peakPattern"
      category-key="start_hour"
      value-key="ride_count"
      tone="secondary"
      density="compact"
      subtitle="作为主趋势的第二层解释区，用于表达哪些时段带来主要波动"
      :meta="`${peakPattern.length} categories`"
      :chart-height="280"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";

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

const compareItems = computed(() => [
  { label: "当前窗口", value: String(compare.value.current ?? "--") },
  { label: "上一窗口", value: String(compare.value.previous ?? "--") },
  { label: "变化率", value: String(compare.value.change_rate ?? "--") },
]);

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
          highlights: [...peakPattern.value]
            .sort((a, b) => Number(b.ride_count ?? 0) - Number(a.ride_count ?? 0))
            .slice(0, 3),
        },
      ],
      priorityEntities: [
        compare.value,
        ...series.value.slice(-2),
        ...[...peakPattern.value]
          .sort((a, b) => Number(b.ride_count ?? 0) - Number(a.ride_count ?? 0))
          .slice(0, 3),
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

<style scoped>
.timeseries-view {
  align-items: stretch;
}

.compare-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.compare-card__header h3,
.compare-stat__label,
.compare-stat__value {
  margin: 0;
}

.compare-card__meta,
.compare-card__hint {
  margin: 6px 0 0;
  color: var(--muted);
  font-size: var(--text-xs);
  line-height: 1.6;
}

.compare-card__stack {
  display: grid;
  gap: 10px;
}

.compare-stat {
  padding: 14px;
  border-radius: var(--radius-md);
  border: 1px solid rgba(15, 23, 42, 0.08);
  background: rgba(255, 255, 255, 0.86);
}

.compare-stat__label {
  color: var(--muted);
  font-size: var(--text-xs);
  letter-spacing: 0.04em;
}

.compare-stat__value {
  margin-top: 8px;
  color: var(--text);
  font-size: clamp(22px, 2vw, 28px);
  font-weight: 700;
  line-height: 1.1;
}

@media (max-width: 1024px) {
  .compare-card {
    grid-column: span 12;
  }

  .compare-card__stack {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .compare-card__stack {
    grid-template-columns: 1fr;
  }
}
</style>
