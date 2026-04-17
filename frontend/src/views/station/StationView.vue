<template>
  <ViewState v-if="status !== 'success'" :status="status" :message="errorMessage" @retry="load" />
  <div v-else class="page-grid">
    <div class="panel span-4">
      <h3>站点排行</h3>
      <el-table :data="ranking" size="small" @row-click="selectStation">
        <el-table-column prop="station_name" label="站点" />
        <el-table-column prop="ride_count" label="骑行量" />
      </el-table>
    </div>
    <div class="panel span-8">
      <h3>站点画像</h3>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="站点">{{ profile.station?.station_name ?? "--" }}</el-descriptions-item>
        <el-descriptions-item label="区域">{{ profile.station?.region_name ?? "--" }}</el-descriptions-item>
        <el-descriptions-item label="出发量">{{ profile.depart_count ?? "--" }}</el-descriptions-item>
        <el-descriptions-item label="到达量">{{ profile.arrive_count ?? "--" }}</el-descriptions-item>
        <el-descriptions-item label="净流出">{{ profile.net_outflow ?? "--" }}</el-descriptions-item>
        <el-descriptions-item label="高峰时段">{{ profile.peak_hour ?? "--" }}</el-descriptions-item>
      </el-descriptions>
    </div>
    <MetricLineChart class="span-12" title="日度画像趋势" :points="dailyProfile" x-key="start_date" y-key="depart_count" color="#ef4444" />
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from "vue";

import { analyticsApi } from "@/api/analytics";
import ViewState from "@/components/ViewState.vue";
import MetricLineChart from "@/components/charts/MetricLineChart.vue";
import { useFilterStore } from "@/stores/filters";
import type { ViewStatus } from "@/types/ui";
import { getErrorMessage } from "@/utils/request";

const store = useFilterStore();
const ranking = ref<Array<Record<string, any>>>([]);
const profile = ref<Record<string, any>>({});
const dailyProfile = ref<Array<Record<string, unknown>>>([]);
const selectedStationId = ref("ST001");
const status = ref<ViewStatus>("idle");
const errorMessage = ref("");

async function loadRanking() {
  const response = await analyticsApi.getStationRanking(store.filters);
  ranking.value = response.data.data;
  if (ranking.value.length && !selectedStationId.value) {
    selectedStationId.value = ranking.value[0].station_id;
  }
}

async function loadDetails() {
  const [profileRes, dailyRes] = await Promise.all([
    analyticsApi.getStationProfile(selectedStationId.value, store.filters),
    analyticsApi.getStationDailyProfile(selectedStationId.value, store.filters),
  ]);
  profile.value = profileRes.data.data;
  dailyProfile.value = dailyRes.data.data;
}

function selectStation(row: Record<string, any>) {
  selectedStationId.value = row.station_id;
  loadDetails();
}

async function load() {
  status.value = "loading";
  errorMessage.value = "";
  try {
    await loadRanking();
    if (!ranking.value.length) {
      profile.value = {};
      dailyProfile.value = [];
      status.value = "empty";
      return;
    }
    selectedStationId.value = ranking.value[0].station_id;
    await loadDetails();
    status.value = "success";
  } catch (error) {
    status.value = "error";
    errorMessage.value = getErrorMessage(error);
  }
}

onMounted(load);
watch(() => store.filters, load, { deep: true });
</script>
