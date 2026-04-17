<template>
  <div class="panel">
    <h3>{{ title }}</h3>
    <VChart ref="chartRef" class="chart" :option="option" autoresize />
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import VChart from "vue-echarts";

const props = defineProps<{
  title: string;
  points: Array<Record<string, unknown>>;
  categoryKey: string;
  valueKey: string;
}>();

const chartRef = ref<InstanceType<typeof VChart> | null>(null);

const option = computed(() => ({
  color: ["#f59e0b"],
  tooltip: { trigger: "axis" },
  xAxis: {
    type: "category",
    data: props.points.map((item) => item[props.categoryKey]),
    axisLabel: { rotate: 20 },
  },
  yAxis: { type: "value" },
  grid: { top: 24, right: 16, bottom: 40, left: 40 },
  series: [
    {
      type: "bar",
      barWidth: 24,
      data: props.points.map((item) => item[props.valueKey]),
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
.chart {
  height: 280px;
  width: 100%;
}
</style>
