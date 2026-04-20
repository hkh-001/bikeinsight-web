<template>
  <div class="panel panel--chart map-card" :class="[`map-card--${tone}`]">
    <div class="map-header">
      <div class="map-heading">
        <h3>{{ title }}</h3>
        <p v-if="subtitle" class="map-subtitle">{{ subtitle }}</p>
        <p class="map-meta">{{ metaText }}</p>
      </div>
    </div>
    <div ref="container" class="map"></div>
  </div>
</template>

<script setup lang="ts">
import L from "leaflet";
import { computed, onMounted, ref, watch, withDefaults } from "vue";

const props = withDefaults(
  defineProps<{
    title: string;
    points?: Array<Record<string, any>>;
    flows?: Array<Record<string, any>>;
    metricKey?: string;
    metricLabel?: string;
    subtitle?: string;
    meta?: string;
    tone?: "primary" | "secondary";
    mapHeight?: number;
  }>(),
  {
    points: () => [],
    flows: () => [],
    metricKey: "ride_count",
    metricLabel: "Rides",
    tone: "primary",
    mapHeight: 336,
  },
);

const metaText = computed(() => {
  if (props.meta) return props.meta;
  if (props.flows.length > 0) return `${props.flows.length} flows`;
  return `${props.points.length} stations`;
});

const container = ref<HTMLElement | null>(null);
let map: L.Map | null = null;
let layerGroup: L.LayerGroup | null = null;

function renderLayers() {
  if (!map || !layerGroup) return;
  layerGroup.clearLayers();

  props.points.forEach((point) => {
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

  props.flows.forEach((flow) => {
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
        weight: Math.max(2, Math.min((Number(flow.flow_count ?? 0) / 2), 6)),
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

watch(
  () => [props.points, props.flows],
  () => {
    renderLayers();
    map?.invalidateSize();
  },
  { deep: true },
);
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

.map-heading {
  min-width: 0;
}

.map-heading h3 {
  margin: 0;
}

.map-subtitle,
.map-meta {
  margin: 6px 0 0;
}

.map-subtitle {
  color: var(--text-soft);
  font-size: var(--text-sm);
  line-height: 1.55;
}

.map-meta {
  color: var(--muted);
  font-size: var(--text-xs);
}

.map {
  height: v-bind('`${props.mapHeight}px`');
  border-radius: var(--radius-md);
  overflow: hidden;
}

.map-card--primary .map-heading h3 {
  font-size: clamp(18px, 1.5vw, 22px);
}

.map-card--primary {
  gap: 16px;
}

@media (max-width: 1024px) {
  .map-header {
    gap: 10px;
  }
}

@media (max-width: 768px) {
  .map-header {
    flex-direction: column;
  }

  .map {
    height: min(v-bind('`${props.mapHeight}px`'), 300px);
  }
}
</style>
