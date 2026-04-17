<template>
  <div class="shell">
    <aside class="sidebar panel">
      <div>
        <p class="eyebrow">BikeInsight</p>
        <h1>共享单车时空出行可视化系统</h1>
      </div>
      <el-menu :default-active="route.path" class="nav-menu" @select="handleMenuSelect">
        <el-menu-item index="/dashboard">总览 Dashboard</el-menu-item>
        <el-menu-item index="/timeseries">时序分析</el-menu-item>
        <el-menu-item index="/spatial">空间分布</el-menu-item>
        <el-menu-item index="/od">OD 流向</el-menu-item>
        <el-menu-item index="/station">站点画像</el-menu-item>
        <el-menu-item index="/realtime">实时监控</el-menu-item>
      </el-menu>
    </aside>

    <section class="content">
      <header class="topbar panel">
        <div>
          <p class="eyebrow">MVP Workspace</p>
          <h2>{{ route.meta.title }}</h2>
        </div>
        <GlobalFilterBar />
      </header>
      <main class="view-shell">
        <RouterView v-slot="{ Component, route: currentRoute }">
          <component :is="Component" :key="currentRoute.fullPath" />
        </RouterView>
      </main>
    </section>

    <aside class="assistant-rail">
      <AiDrawer />
    </aside>
  </div>
</template>

<script setup lang="ts">
import { RouterView, useRoute, useRouter } from "vue-router";

import AiDrawer from "@/components/AiDrawer.vue";
import GlobalFilterBar from "@/components/GlobalFilterBar.vue";

const route = useRoute();
const router = useRouter();

function handleMenuSelect(index: string) {
  if (route.path !== index) {
    router.push(index);
  }
}
</script>

<style scoped>
.shell {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr) 320px;
  min-height: 100vh;
  gap: 18px;
  padding: 18px;
  align-items: start;
}

.sidebar {
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  align-items: stretch;
  gap: 28px;
}

.content {
  display: grid;
  grid-template-rows: auto 1fr;
  gap: 18px;
  min-width: 0;
}

.assistant-rail {
  position: sticky;
  top: 18px;
  align-self: start;
  min-width: 0;
  height: calc(100vh - 36px);
}

.topbar {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
}

.view-shell {
  min-width: 0;
  overflow: visible;
}

.eyebrow {
  margin: 0 0 8px;
  text-transform: uppercase;
  letter-spacing: 0.14em;
  color: var(--primary);
  font-size: 12px;
}

h1,
h2 {
  margin: 0;
}

.nav-menu {
  border-right: none;
  background: transparent;
}

@media (max-width: 1400px) {
  .shell {
    grid-template-columns: 260px minmax(0, 1fr) 300px;
  }
}

@media (max-width: 1200px) {
  .shell {
    grid-template-columns: 260px minmax(0, 1fr);
  }

  .assistant-rail {
    position: static;
    height: auto;
  }
}
</style>
