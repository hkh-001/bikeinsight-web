<template>
  <div class="panel kpi-card">
    <p class="muted">{{ label }}</p>
    <h2>{{ value }}</h2>
    <small>{{ hint }}</small>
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
  min-height: 130px;
}

h2 {
  margin: 12px 0 8px;
  font-size: 34px;
}
</style>
