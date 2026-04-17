<template>
  <div v-if="!ready" class="app-loading">
    <el-skeleton :rows="6" animated />
  </div>
  <RouterView v-else />
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import { RouterView } from "vue-router";

import { useFilterStore } from "@/stores/filters";

const store = useFilterStore();
const ready = ref(false);

onMounted(async () => {
  await store.initializeFromCoverage();
  ready.value = true;
});
</script>

<style scoped>
.app-loading {
  padding: 32px;
}
</style>
