<template>
  <div class="panel panel--kpi kpi-card">
    <div class="kpi-card__header">
      <p class="kpi-card__label">{{ label }}</p>
    </div>
    <div class="kpi-card__value">{{ value }}</div>
    <p v-if="hint" class="kpi-card__hint">{{ hint }}</p>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  label: string;
  value: unknown;
  hint?: string;
}>();
</script>

<style scoped>
.kpi-card {
  min-height: 138px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14px;
}

.kpi-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.kpi-card__label {
  margin: 0;
  color: var(--muted);
  font-size: var(--text-xs);
  letter-spacing: 0.04em;
}

.kpi-card__value {
  font-size: clamp(30px, 3.2vw, 38px);
  font-weight: 700;
  line-height: 1.05;
  color: var(--text);
  letter-spacing: -0.03em;
  word-break: break-word;
}

.kpi-card__hint {
  margin: 0;
  color: var(--text-soft);
  font-size: var(--text-sm);
  line-height: 1.45;
}

@media (max-width: 1280px) {
  .kpi-card {
    min-height: 126px;
    gap: 12px;
  }
}

@media (max-width: 768px) {
  .kpi-card {
    min-height: 0;
    gap: 10px;
  }

  .kpi-card__value {
    font-size: clamp(28px, 9vw, 34px);
  }
}
</style>
