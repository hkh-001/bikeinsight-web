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
  xKey: string;
  yKey: string;
  color?: string;
}>();

const chartRef = ref<InstanceType<typeof VChart> | null>(null);

const option = computed(() => ({
  color: [props.color ?? "#0f766e"],
  tooltip: { trigger: "axis" },
  xAxis: {
    type: "category",
    data: props.points.map((item) => item[props.xKey]),
  },
  yAxis: { type: "value" },
  grid: { top: 24, right: 16, bottom: 24, left: 40 },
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
.chart {
  height: 280px;
  width: 100%;
}
</style>
