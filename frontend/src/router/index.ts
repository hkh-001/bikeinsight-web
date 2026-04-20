import { createRouter, createWebHistory } from "vue-router";

import AppShell from "@/layout/AppShell.vue";
import DashboardView from "@/views/dashboard/DashboardView.vue";
import TimeSeriesView from "@/views/timeseries/TimeSeriesView.vue";
import SpatialView from "@/views/spatial/SpatialView.vue";
import ODView from "@/views/od/OdView.vue";
import StationView from "@/views/station/StationView.vue";
import RealtimeView from "@/views/realtime/RealtimeView.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/",
      component: AppShell,
      redirect: "/dashboard",
      children: [
        { path: "dashboard", component: DashboardView, meta: { title: "总览 Dashboard" } },
        { path: "timeseries", component: TimeSeriesView, meta: { title: "时序分析" } },
        { path: "spatial", component: SpatialView, meta: { title: "空间分布" } },
        { path: "od", component: ODView, meta: { title: "OD 流向分析" } },
        { path: "station", component: StationView, meta: { title: "站点画像" } },
        { path: "realtime", component: RealtimeView, meta: { title: "实时监控" } },
      ],
    },
  ],
});

export default router;
