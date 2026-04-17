<template>
  <div class="panel state-panel">
    <el-skeleton v-if="status === 'loading'" :rows="6" animated />
    <el-result v-else-if="status === 'error'" icon="error" title="加载失败" :sub-title="message">
      <template #extra>
        <el-button type="primary" @click="$emit('retry')">重试</el-button>
      </template>
    </el-result>
    <el-empty v-else-if="status === 'empty'" description="当前筛选条件下暂无数据" />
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
  min-height: 280px;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
