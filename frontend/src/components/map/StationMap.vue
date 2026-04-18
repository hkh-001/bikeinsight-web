<template>
  <div class="panel panel--chart map-card">
    <div class="map-header">
      <div class="map-heading">
        <h3>{{ title }}</h3>
        <p class="map-meta">{{ props.points.length }} stations</p>
      </div>
    </div>
    <div ref="container" class="map"></div>
  </div>
</template>

<script setup lang="ts">
import L from "leaflet";
import { onMounted, ref, watch, withDefaults } from "vue";

const props = withDefaults(defineProps<{
  title: string;
  points?: Array<Record<string, any>>;
  flows?: Array<Record<string, any>>;
  metricKey?: string;
  metricLabel?: string;
}>(), {
  points: () => [],
  flows: () => [],
  metricKey: "ride_count",
  metricLabel: "Rides",
});

const container = ref<HTMLElement | null>(null);
let map: L.Map | null = null;
let layerGroup: L.LayerGroup | null = null;

function renderLayers() {
  if (!map || !layerGroup) return;
  layerGroup.clearLayers();

  props.points?.forEach((point) => {
    if (typeof point.lat !== "number" || typeof point.lng !== "number") return;
    const metricValue = Number(point[props.metricKey] ?? 0);
    const circle = L.circleMarker([point.lat, point.lng], {
      radius: 5 + Math.min(metricValue / 2, 10),
      color: "#0f766e",
      fillColor: "#34d399",
      fillOpacity: 0.6,
    });
    circle.bindPopup(`${point.station_name ?? "Station"}<br/>${props.metricLabel}: ${metricValue}`);
    circle.addTo(layerGroup!);
  });

  props.flows?.forEach((flow) => {
    if (
      typeof flow.origin_lat !== "number" ||
      typeof flow.origin_lng !== "number" ||
      typeof flow.dest_lat !== "number" ||
      typeof flow.dest_lng !== "number"
    ) {
      return;
    }
    const line = L.polyline(
      [
        [flow.origin_lat, flow.origin_lng],
        [flow.dest_lat, flow.dest_lng],
      ],
      {
        color: "#f59e0b",
        weight: Math.max(2, Math.min((((flow.flow_count as number | undefined) ?? 0) / 2), 6)),
        opacity: 0.65,
      },
    );
    line.bindPopup(`${flow.origin_name ?? "Origin"} -> ${flow.dest_name ?? "Destination"}<br/>Flow: ${flow.flow_count}`);
    line.addTo(layerGroup!);
  });
}

onMounted(() => {
  if (!container.value) return;
  map = L.map(container.value, { zoomControl: false }).setView([31.2265, 121.4738], 13);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);
  layerGroup = L.layerGroup().addTo(map);
  renderLayers();
});

watch(() => [props.points, props.flows], renderLayers, { deep: true });
</script>

<style scoped>
.map-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.map-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.map-heading h3 {
  margin: 0;
}

.map-meta {
  margin: 6px 0 0;
  color: var(--muted);
  font-size: var(--text-xs);
}

.map {
  height: 336px;
  border-radius: var(--radius-md);
  overflow: hidden;
}
</style>
