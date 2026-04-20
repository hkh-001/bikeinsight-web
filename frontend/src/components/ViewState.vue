<template>
  <div class="panel state-panel" :class="`state-panel--${status}`">
    <div v-if="status === 'loading'" class="state-card state-card--loading">
      <div class="state-card__icon">···</div>
      <div class="state-card__body">
        <h3>加载中</h3>
        <p class="state-card__text">正在准备当前视图的数据与图表，请稍候。</p>
      </div>
      <el-skeleton :rows="4" animated />
    </div>

    <div v-else-if="status === 'error'" class="state-card state-card--error">
      <div class="state-card__icon">!</div>
      <div class="state-card__body">
        <h3>加载失败</h3>
        <p class="state-card__text">{{ message || "当前视图暂时不可用，请稍后重试。" }}</p>
      </div>
      <el-button type="primary" @click="$emit('retry')">重试</el-button>
    </div>

    <div v-else-if="status === 'empty'" class="state-card state-card--empty">
      <div class="state-card__icon">0</div>
      <div class="state-card__body">
        <h3>暂无数据</h3>
        <p class="state-card__text">当前筛选条件下暂无数据，可调整筛选范围后再试。</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { ViewStatus } from "@/types/ui";

defineProps<{
  status: ViewStatus;
  message?: string;
}>();

defineEmits<{
  retry: [];
}>();
</script>

<style scoped>
.state-panel {
  min-height: 320px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.state-card {
  width: min(100%, 520px);
  display: grid;
  gap: 16px;
  justify-items: start;
  padding: 22px;
  border-radius: var(--radius-lg);
  border: 1px solid rgba(15, 23, 42, 0.08);
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(247, 250, 252, 0.96));
}

.state-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background: rgba(15, 118, 110, 0.1);
  color: var(--primary);
  font-weight: 700;
  letter-spacing: 0.08em;
}

.state-card__body {
  display: grid;
  gap: 8px;
}

.state-card__body h3,
.state-card__text {
  margin: 0;
}

.state-card__text {
  color: var(--text-soft);
  line-height: 1.6;
}

.state-card :deep(.el-skeleton) {
  width: 100%;
}

.state-card--error .state-card__icon {
  background: rgba(220, 38, 38, 0.1);
  color: var(--danger);
}

.state-card--empty .state-card__icon {
  background: rgba(245, 158, 11, 0.12);
  color: #b45309;
}

@media (max-width: 768px) {
  .state-panel {
    min-height: 260px;
  }

  .state-card {
    padding: 18px;
  }
}
</style>
