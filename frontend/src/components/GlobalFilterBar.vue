<template>
  <div class="filter-bar">
    <div class="filter-bar__meta">
      <span class="coverage-label">历史覆盖范围</span>
      <span class="coverage-value">{{ store.coverage.history_label ?? "暂无数据" }}</span>
      <span v-if="isRealtimeRoute" class="coverage-note">实时监控页不会使用历史日期筛选。</span>
    </div>

    <div class="filter-bar__controls">
      <div class="filter-group filter-group--primary">
        <el-date-picker
          v-model="dateRange"
          class="control control--date"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          @change="applyDateRange"
        />
        <el-select v-model="local.time_granularity" class="control control--sm" @change="commit">
          <el-option label="小时" value="hour" />
          <el-option label="天" value="day" />
          <el-option label="周" value="week" />
          <el-option label="月" value="month" />
        </el-select>
        <el-select v-model="local.user_type" clearable placeholder="用户类型" class="control control--sm" @change="commit">
          <el-option label="订阅用户" value="subscriber" />
          <el-option label="临时用户" value="casual" />
        </el-select>
      </div>

      <div class="filter-group filter-group--secondary">
        <el-select
          v-model="local.region_ids"
          multiple
          collapse-tags
          collapse-tags-tooltip
          clearable
          placeholder="区域"
          class="control control--md"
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
          class="control control--lg"
          @change="commit"
        >
          <el-option
            v-for="station in stationOptions"
            :key="String(station.station_id)"
            :label="String(station.station_name)"
            :value="String(station.station_id)"
          />
        </el-select>
        <el-select v-model="local.bike_type" clearable placeholder="车辆类型" class="control control--sm" @change="commit">
          <el-option label="普通单车" value="classic" />
          <el-option label="电助力单车" value="e-bike" />
        </el-select>
        <el-input-number v-model="local.top_n" class="control control--xs" :min="3" :max="20" @change="commit" />
      </div>

      <div class="filter-bar__actions">
        <el-button @click="reset">重置</el-button>
      </div>
    </div>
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
  display: grid;
  gap: 12px;
  min-width: 0;
}

.filter-bar__meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  min-width: 0;
}

.filter-bar__controls {
  display: flex;
  align-items: flex-start;
  justify-content: flex-end;
  gap: 12px;
  flex-wrap: wrap;
  min-width: 0;
}

.filter-group,
.filter-bar__actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  min-width: 0;
}

.filter-group--primary {
  flex: 1 1 360px;
}

.filter-group--secondary {
  flex: 999 1 420px;
  justify-content: flex-end;
}

.filter-bar__actions {
  flex: 0 0 auto;
}

.control {
  min-width: 0;
}

.control--date {
  width: min(100%, 320px);
}

.control--xs {
  width: 96px;
}

.control--sm {
  width: 128px;
}

.control--md {
  width: 180px;
}

.control--lg {
  width: 220px;
}

.coverage-label {
  color: var(--muted);
  font-size: var(--text-xs);
  letter-spacing: 0.04em;
}

.coverage-value {
  color: var(--text);
  font-weight: 600;
}

.coverage-note {
  color: var(--primary);
  font-size: var(--text-xs);
}

@media (max-width: 1280px) {
  .filter-bar {
    gap: 10px;
  }

  .filter-bar__controls {
    justify-content: stretch;
    gap: 10px;
  }

  .filter-group--secondary {
    justify-content: flex-start;
  }
}

@media (max-width: 1024px) {
  .filter-bar {
    gap: 12px;
  }

  .filter-bar__controls {
    flex-direction: column;
    align-items: stretch;
  }

  .filter-group,
  .filter-bar__actions {
    width: 100%;
  }

  .filter-group {
    gap: 8px;
  }

  .filter-group--secondary {
    justify-content: flex-start;
  }

  .filter-bar__actions {
    justify-content: flex-start;
  }
}

@media (max-width: 768px) {
  .filter-bar__meta {
    gap: 6px;
  }

  .control,
  .control--date,
  .control--xs,
  .control--sm,
  .control--md,
  .control--lg {
    width: 100%;
  }

  .filter-group,
  .filter-bar__actions {
    gap: 8px;
  }
}
</style>
