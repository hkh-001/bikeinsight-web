<template>
  <div class="panel panel--chart chart-card" :class="[`chart-card--${tone}`, `chart-card--${density}`]">
    <div class="chart-card__header">
      <div class="chart-card__heading">
        <h3>{{ title }}</h3>
        <p v-if="subtitle" class="chart-card__subtitle">{{ subtitle }}</p>
        <p class="chart-card__meta">{{ metaText }}</p>
      </div>
    </div>
    <VChart ref="chartRef" class="chart" :option="option" autoresize />
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import VChart from "vue-echarts";

const props = defineProps<{
  title: string;
  points: Array<Record<string, unknown>>;
  xKey: string;
  yKey: string;
  color?: string;
  subtitle?: string;
  meta?: string;
  tone?: "primary" | "secondary";
  density?: "default" | "compact";
  chartHeight?: number;
}>();

const chartRef = ref<InstanceType<typeof VChart> | null>(null);

const metaText = computed(() => props.meta ?? `${props.points.length} points`);

const option = computed(() => ({
  color: [props.color ?? "#0f766e"],
  tooltip: { trigger: "axis" },
  xAxis: {
    type: "category",
    data: props.points.map((item) => item[props.xKey]),
  },
  yAxis: { type: "value" },
  grid: { top: 28, right: 16, bottom: 28, left: 44 },
  series: [
    {
      type: "line",
      smooth: true,
      areaStyle: { opacity: 0.16 },
      data: props.points.map((item) => item[props.yKey]),
    },
  ],
}));

function resizeChart() {
  chartRef.value?.resize();
}

watch(
  () => props.points,
  async () => {
    await nextTick();
    resizeChart();
  },
  { deep: true },
);

onMounted(() => {
  nextTick().then(resizeChart);
  window.addEventListener("resize", resizeChart);
});

onUnmounted(() => {
  window.removeEventListener("resize", resizeChart);
});
</script>

<style scoped>
.chart-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.chart-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.chart-card__heading {
  min-width: 0;
}

.chart-card__heading h3 {
  margin: 0;
}

.chart-card__subtitle,
.chart-card__meta {
  margin: 6px 0 0;
}

.chart-card__subtitle {
  color: var(--text-soft);
  font-size: var(--text-sm);
}

.chart-card__meta {
  color: var(--muted);
  font-size: var(--text-xs);
}

.chart {
  height: v-bind('`${props.chartHeight ?? 300}px`');
  width: 100%;
}

.chart-card--primary {
  gap: 16px;
}

.chart-card--primary .chart-card__heading h3 {
  font-size: clamp(18px, 1.5vw, 22px);
}

.chart-card--secondary .chart-card__heading h3 {
  font-size: var(--text-lg);
}

.chart-card--compact {
  gap: 12px;
}

@media (max-width: 1024px) {
  .chart-card__header {
    gap: 10px;
  }
}

@media (max-width: 768px) {
  .chart-card__header {
    flex-direction: column;
  }

  .chart {
    height: min(v-bind('`${props.chartHeight ?? 300}px`'), 280px);
  }
}
</style>
