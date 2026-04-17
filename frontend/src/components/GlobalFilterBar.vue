<template>
  <div class="filter-bar">
    <div class="coverage-block">
      <span class="coverage-label">历史覆盖范围</span>
      <span class="coverage-value">{{ store.coverage.history_label ?? "暂无数据" }}</span>
      <span v-if="isRealtimeRoute" class="coverage-note">实时监控页不会使用历史日期筛选。</span>
    </div>
    <el-date-picker
      v-model="dateRange"
      type="daterange"
      range-separator="至"
      start-placeholder="开始日期"
      end-placeholder="结束日期"
      value-format="YYYY-MM-DD"
      @change="applyDateRange"
    />
    <el-select v-model="local.time_granularity" style="width: 120px" @change="commit">
      <el-option label="小时" value="hour" />
      <el-option label="天" value="day" />
      <el-option label="周" value="week" />
      <el-option label="月" value="month" />
    </el-select>
    <el-select v-model="local.user_type" clearable placeholder="用户类型" style="width: 120px" @change="commit">
      <el-option label="订阅用户" value="subscriber" />
      <el-option label="临时用户" value="casual" />
    </el-select>
    <el-select
      v-model="local.region_ids"
      multiple
      collapse-tags
      collapse-tags-tooltip
      clearable
      placeholder="区域"
      style="width: 180px"
      @change="commit"
    >
      <el-option
        v-for="region in regionOptions"
        :key="String(region.region_id)"
        :label="String(region.region_name)"
        :value="String(region.region_id)"
      />
    </el-select>
    <el-select
      v-model="local.station_ids"
      multiple
      collapse-tags
      collapse-tags-tooltip
      clearable
      placeholder="站点"
      style="width: 200px"
      @change="commit"
    >
      <el-option
        v-for="station in stationOptions"
        :key="String(station.station_id)"
        :label="String(station.station_name)"
        :value="String(station.station_id)"
      />
    </el-select>
    <el-select v-model="local.bike_type" clearable placeholder="车辆类型" style="width: 120px" @change="commit">
      <el-option label="普通单车" value="classic" />
      <el-option label="电助力单车" value="e-bike" />
    </el-select>
    <el-input-number v-model="local.top_n" :min="3" :max="20" @change="commit" />
    <el-button @click="reset">重置</el-button>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRoute } from "vue-router";

import { analyticsApi } from "@/api/analytics";
import { useFilterStore } from "@/stores/filters";

const route = useRoute();
const store = useFilterStore();
const local = reactive({ ...store.filters });
const dateRange = ref<[string, string] | []>([store.filters.start_date, store.filters.end_date]);
const regionOptions = ref<Array<Record<string, unknown>>>([]);
const stationOptions = ref<Array<Record<string, unknown>>>([]);
const isRealtimeRoute = computed(() => route.path === "/realtime");

watch(
  () => store.filters,
  (filters) => {
    Object.assign(local, filters);
    dateRange.value = [filters.start_date, filters.end_date];
  },
  { deep: true },
);

function applyDateRange(value: [string, string] | []) {
  if (Array.isArray(value) && value.length === 2) {
    store.patchFilters({ start_date: value[0], end_date: value[1] });
  }
}

function commit() {
  store.patchFilters({ ...local });
}

function reset() {
  store.resetFilters();
}

async function loadOptions() {
  const [regionsRes, stationsRes] = await Promise.all([analyticsApi.getRegions(), analyticsApi.getStationOptions()]);
  regionOptions.value = regionsRes.data.data;
  stationOptions.value = stationsRes.data.data;
}

onMounted(loadOptions);
</script>

<style scoped>
.filter-bar {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.coverage-block {
  margin-right: auto;
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.coverage-label {
  color: #64748b;
  font-size: 12px;
  letter-spacing: 0.04em;
}

.coverage-value {
  color: #0f172a;
  font-weight: 600;
}

.coverage-note {
  color: #0f766e;
  font-size: 12px;
}
</style>
