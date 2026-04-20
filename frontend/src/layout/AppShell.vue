<template>
  <div class="shell">
    <aside class="sidebar panel panel--subtle">
      <div class="sidebar-brand">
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
      <header class="topbar panel panel--subtle">
        <div class="topbar-heading">
          <p class="eyebrow">MVP Workspace</p>
          <h2>{{ route.meta.title }}</h2>
        </div>
        <GlobalFilterBar class="topbar-filters" />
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
  grid-template-columns: var(--sidebar-w) minmax(0, 1fr) var(--assistant-w);
  min-height: 100vh;
  gap: var(--grid-gap);
  padding: var(--page-pad);
  align-items: start;
}

.sidebar {
  position: sticky;
  top: var(--page-pad);
  display: flex;
  flex-direction: column;
  gap: 24px;
  min-width: 0;
}

.sidebar-brand {
  display: grid;
  gap: 8px;
}

.content {
  display: grid;
  grid-template-rows: auto 1fr;
  gap: var(--grid-gap);
  min-width: 0;
}

.topbar {
  display: grid;
  grid-template-columns: minmax(220px, 0.42fr) minmax(0, 1fr);
  gap: 16px 20px;
  align-items: start;
}

.topbar-heading,
.topbar-filters {
  min-width: 0;
}

.assistant-rail {
  position: sticky;
  top: var(--page-pad);
  align-self: start;
  min-width: 0;
  min-height: 0;
  height: calc(100vh - (var(--page-pad) * 2));
}

.view-shell {
  min-width: 0;
  overflow: visible;
}

.eyebrow {
  margin: 0;
  text-transform: uppercase;
  letter-spacing: 0.14em;
  color: var(--primary);
  font-size: var(--text-xs);
  font-weight: 600;
}

h1,
h2 {
  margin: 0;
}

.nav-menu {
  border-right: none;
  background: transparent;
}

:deep(.nav-menu .el-menu-item) {
  min-height: 44px;
  border-radius: 12px;
  margin-bottom: 4px;
}

:deep(.nav-menu .el-menu-item.is-active) {
  background: rgba(15, 118, 110, 0.1);
  color: var(--primary);
}

:deep(.nav-menu .el-menu-item:hover) {
  background: rgba(15, 118, 110, 0.06);
}

@media (max-width: 1440px) {
  .topbar {
    grid-template-columns: minmax(200px, 0.36fr) minmax(0, 1fr);
  }
}

@media (max-width: 1280px) {
  .sidebar {
    gap: 20px;
  }

  .topbar {
    grid-template-columns: minmax(180px, 0.34fr) minmax(0, 1fr);
  }
}

@media (max-width: 1100px) {
  .shell {
    grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
  }

  .assistant-rail {
    display: none;
  }

  .topbar {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .shell {
    grid-template-columns: minmax(0, 1fr);
  }

  .sidebar,
  .assistant-rail {
    display: block;
    position: static;
    top: auto;
    height: auto;
  }

  .sidebar {
    gap: 16px;
  }

  .topbar {
    gap: 14px;
  }
}
</style>
