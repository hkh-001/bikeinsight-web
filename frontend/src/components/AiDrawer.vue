<template>
  <aside class="drawer panel panel--ai">
    <div class="drawer-top">
      <div class="drawer-header">
        <div class="drawer-title">
          <p class="eyebrow">AI Assistant</p>
          <h3>页面摘要与受控分析</h3>
        </div>
        <div class="status-tags">
          <el-tag size="small" :type="statusTagType">
            {{ sourceLabel }}
          </el-tag>
          <el-tag size="small" effect="plain">{{ modelLabel }}</el-tag>
        </div>
      </div>

      <section class="context-card">
        <div class="compact-head">
          <h4>当前页面</h4>
          <el-tag size="small" effect="plain">{{ displayPageTitle }}</el-tag>
        </div>
        <p class="compact-text">{{ currentPageDescription }}</p>
      </section>

      <div class="context-grid">
        <section class="compact-card panel--subtle">
          <div class="compact-head">
            <h4>当前筛选</h4>
            <span class="muted">{{ filterChipCount }} active</span>
          </div>
          <div class="chip-list compact-chip-list">
            <span v-for="item in visibleFilterChips" :key="item" class="filter-chip">{{ item }}</span>
            <button
              v-if="hiddenFilterChipCount > 0"
              type="button"
              class="text-toggle"
              @click="showAllFilters = !showAllFilters"
            >
              {{ showAllFilters ? "收起" : `+${hiddenFilterChipCount} 更多` }}
            </button>
          </div>
        </section>

        <section class="compact-card scope-card">
          <div class="compact-head">
            <h4>回答范围</h4>
            <el-tag size="small" effect="plain">{{ resultModeLabel }}</el-tag>
          </div>
          <p class="compact-text">{{ scopeNotice }}</p>
          <p v-if="isLoading" class="status-note">正在等待 AI 返回结果，请稍候。</p>
          <p v-else-if="resultMeta.fallback_in_use" class="status-note warning-note">
            当前为 fallback 结果，说明真实模型暂不可用或本次调用已回退。
          </p>
          <p v-else class="status-note">
            当前回答来自真实模型，且仅基于当前页面与当前筛选条件。
          </p>
          <p v-if="!isSupportedPage" class="status-note">
            当前 AI 仅覆盖总览、时序分析、实时监控。
          </p>
        </section>
      </div>
    </div>

    <div class="drawer-main">
      <section class="result-card">
        <div class="compact-head result-head">
          <h4>AI 输出</h4>
          <el-tag size="small" effect="plain">{{ resultModeLabel }}</el-tag>
        </div>

        <div v-if="isLoading" class="loading-state">
          <el-skeleton animated :rows="4" />
          <p class="status-note">AI 响应较慢时可能需要几十秒，请勿重复点击按钮。</p>
        </div>

        <div v-else-if="displayError" class="error-state">
          <p class="error-title">本次请求未成功</p>
          <p class="status-note warning-note">{{ displayError }}</p>
        </div>

        <template v-else-if="resultMode === 'summary'">
          <div class="result-block">
            <h5>页面摘要</h5>
            <div class="rich-text">
              <p v-for="item in visibleSummaryParagraphs" :key="item">{{ item }}</p>
            </div>
            <button
              v-if="summaryParagraphs.length > collapsedParagraphLimit"
              type="button"
              class="text-toggle"
              @click="showFullSummary = !showFullSummary"
            >
              {{ showFullSummary ? "收起" : "展开更多" }}
            </button>
          </div>

          <div class="sub-card">
            <div class="compact-head">
              <h5>关键发现</h5>
              <button
                v-if="keyFindings.length > collapsedListLimit"
                type="button"
                class="text-toggle"
                @click="showAllFindings = !showAllFindings"
              >
                {{ showAllFindings ? "收起" : `展开 ${keyFindings.length}` }}
              </button>
            </div>
            <ul v-if="visibleKeyFindings.length" class="bullet-list">
              <li v-for="item in visibleKeyFindings" :key="item">{{ item }}</li>
            </ul>
            <p v-else class="muted">暂无关键发现。</p>
          </div>

          <div class="sub-card">
            <div class="compact-head">
              <h5>风险提示</h5>
              <button
                v-if="risks.length > collapsedListLimit"
                type="button"
                class="text-toggle"
                @click="showAllRisks = !showAllRisks"
              >
                {{ showAllRisks ? "收起" : `展开 ${risks.length}` }}
              </button>
            </div>
            <ul v-if="visibleRisks.length" class="bullet-list">
              <li v-for="item in visibleRisks" :key="item">{{ item }}</li>
            </ul>
            <p v-else class="muted">暂无风险提示。</p>
          </div>
        </template>

        <template v-else-if="resultMode === 'explain'">
          <div class="result-block">
            <h5>图表解读</h5>
            <div class="rich-text">
              <p v-for="item in visibleExplanationParagraphs" :key="item">{{ item }}</p>
            </div>
            <button
              v-if="explanationParagraphs.length > collapsedParagraphLimit"
              type="button"
              class="text-toggle"
              @click="showFullExplanation = !showFullExplanation"
            >
              {{ showFullExplanation ? "收起" : "展开更多" }}
            </button>
          </div>

          <div class="sub-card">
            <div class="compact-head">
              <h5>图表亮点</h5>
              <button
                v-if="highlightRows.length > collapsedListLimit"
                type="button"
                class="text-toggle"
                @click="showAllHighlights = !showAllHighlights"
              >
                {{ showAllHighlights ? "收起" : `展开 ${highlightRows.length}` }}
              </button>
            </div>
            <ul v-if="visibleHighlightRows.length" class="bullet-list">
              <li v-for="item in visibleHighlightRows" :key="item">{{ item }}</li>
            </ul>
            <p v-else class="muted">暂无亮点数据。</p>
          </div>

          <div class="sub-card">
            <div class="compact-head">
              <h5>异常点</h5>
              <button
                v-if="anomalyRows.length > collapsedListLimit"
                type="button"
                class="text-toggle"
                @click="showAllAnomalies = !showAllAnomalies"
              >
                {{ showAllAnomalies ? "收起" : `展开 ${anomalyRows.length}` }}
              </button>
            </div>
            <ul v-if="visibleAnomalyRows.length" class="bullet-list">
              <li v-for="item in visibleAnomalyRows" :key="item">{{ item }}</li>
            </ul>
            <p v-else class="muted">当前图表未返回异常点。</p>
          </div>
        </template>

        <template v-else>
          <div class="result-block">
            <h5>主回答</h5>
            <div class="rich-text">
              <p v-for="item in visibleAnswerParagraphs" :key="item">{{ item }}</p>
            </div>
            <button
              v-if="answerParagraphs.length > collapsedParagraphLimit"
              type="button"
              class="text-toggle"
              @click="showFullAnswer = !showFullAnswer"
            >
              {{ showFullAnswer ? "收起" : "展开更多" }}
            </button>
          </div>

          <div class="sub-card">
            <div class="compact-head">
              <h5>建议追问</h5>
              <button
                v-if="followUps.length > collapsedListLimit"
                type="button"
                class="text-toggle"
                @click="showAllFollowUps = !showAllFollowUps"
              >
                {{ showAllFollowUps ? "收起" : `展开 ${followUps.length}` }}
              </button>
            </div>
            <div v-if="visibleFollowUps.length" class="chip-list">
              <button
                v-for="item in visibleFollowUps"
                :key="item"
                type="button"
                class="follow-up-chip"
                :class="{ 'follow-up-chip--active': isFollowUpActive(item) }"
                :disabled="isLoading"
                @click="runFollowUp(item)"
              >
                {{ item }}
              </button>
            </div>
            <p v-else class="muted">暂无建议追问。</p>
          </div>
        </template>
      </section>
    </div>

    <div class="drawer-bottom">
      <section class="action-card">
        <div class="compact-head">
          <h4>操作</h4>
          <span class="muted">仅针对当前页面</span>
        </div>
        <el-input
          v-model="question"
          type="textarea"
          :rows="3"
          :disabled="isLoading"
          placeholder="请输入围绕当前页面的问题，例如：当前最重要的趋势或异常是什么？"
        />
        <div class="actions">
          <el-button
            type="primary"
            :disabled="!isSupportedPage || isLoading"
            :loading="isLoading && pendingAction === 'ask'"
            @click="ask"
          >
            提问
          </el-button>
          <el-button
            :disabled="!isSupportedPage || isLoading"
            :loading="isLoading && pendingAction === 'summary'"
            @click="loadSummary"
          >
            总结页面
          </el-button>
          <el-button
            :disabled="!isSupportedPage || !primaryChart || isLoading"
            :loading="isLoading && pendingAction === 'explain'"
            @click="explainPrimaryChart"
          >
            解读主图表
          </el-button>
        </div>
      </section>
    </div>
  </aside>
</template>

<script setup lang="ts">
import axios from "axios";
import { computed, ref } from "vue";
import { useRoute } from "vue-router";

import { aiApi } from "@/api/ai";
import { useAiContextStore } from "@/stores/aiContext";
import { useFilterStore } from "@/stores/filters";

type ResultMode = "summary" | "explain" | "ask";
type PendingAction = "summary" | "explain" | "ask" | null;

const route = useRoute();
const filters = useFilterStore();
const aiContext = useAiContextStore();

const collapsedListLimit = 3;
const collapsedParagraphLimit = 2;
const visibleFilterLimit = 3;

const question = ref("Summarize the most important trend or anomaly on this page.");
const resultMode = ref<ResultMode>("summary");
const summaryText = ref("AI 助手已准备就绪，将只基于当前页面与当前筛选条件输出结果。");
const explanationText = ref("");
const answerText = ref("");
const keyFindings = ref<string[]>([]);
const risks = ref<string[]>([
  "回答仅基于当前页面上下文。",
  "当前模式不会直接访问数据库或执行自由 SQL。",
]);
const highlightRows = ref<string[]>([]);
const anomalyRows = ref<string[]>([]);
const followUps = ref<string[]>([
  "总结当前页面最重要的趋势",
  "解读当前页面的主图表",
  "指出当前筛选下最重要的异常",
]);
const resultMeta = ref({
  source: "fallback",
  model_name: "fallback",
  fallback_in_use: true,
});
const displayError = ref("");
const isLoading = ref(false);
const pendingAction = ref<PendingAction>(null);

const showAllFilters = ref(false);
const showFullSummary = ref(false);
const showFullExplanation = ref(false);
const showFullAnswer = ref(false);
const showAllFindings = ref(false);
const showAllRisks = ref(false);
const showAllHighlights = ref(false);
const showAllAnomalies = ref(false);
const showAllFollowUps = ref(false);
const activeFollowUp = ref("");

const supportedPages = ["dashboard", "timeseries", "realtime", "station", "spatial", "od"];
const pageLabels: Record<string, string> = {
  dashboard: "总览 Dashboard",
  timeseries: "时序分析",
  realtime: "实时监控",
  spatial: "空间分布",
  od: "OD 流向分析",
};

const primaryChart = computed(() => aiContext.context.chartSummaries[0]);
const currentPageKey = computed(() => route.path.replace("/", "") || "dashboard");
const isSupportedPage = computed(() => supportedPages.includes(currentPageKey.value));
const displayPageTitle = computed(() => pageLabels[currentPageKey.value] ?? aiContext.context.pageTitle ?? "Unknown Page");
const currentPageDescription = computed(() => `当前 AI 分析聚焦于 ${displayPageTitle.value} 页面，页面切换后此处上下文会同步更新。`);
const scopeNotice = computed(() => "回答仅基于当前页面与当前筛选条件，不会跨页面引用，也不会进行全库自由问答。");
const modelLabel = computed(() => {
  if (isLoading.value) return "请求中";
  return String(resultMeta.value.model_name || "--");
});
const sourceLabel = computed(() => {
  if (isLoading.value) return "处理中";
  return resultMeta.value.source === "model" ? "模型回答" : "Fallback 回答";
});
const statusTagType = computed(() => {
  if (isLoading.value) return "info";
  return resultMeta.value.fallback_in_use ? "warning" : "success";
});
const resultModeLabel = computed(() => {
  if (resultMode.value === "summary") return "页面摘要";
  if (resultMode.value === "explain") return "图表解读";
  return "受控问答";
});

const filterChips = computed(() => {
  const { start_date, end_date, region_ids, station_ids, user_type, bike_type } = filters.filters;
  const chips = [`时间 ${start_date} → ${end_date}`];
  if (region_ids.length) chips.push(`区域 ${region_ids.join(", ")}`);
  if (station_ids.length) chips.push(`站点 ${station_ids.join(", ")}`);
  if (user_type) chips.push(`用户 ${user_type}`);
  if (bike_type) chips.push(`车辆 ${bike_type}`);
  return chips;
});
const filterChipCount = computed(() => filterChips.value.length);
const visibleFilterChips = computed(() =>
  showAllFilters.value ? filterChips.value : filterChips.value.slice(0, visibleFilterLimit),
);
const hiddenFilterChipCount = computed(() => Math.max(filterChips.value.length - visibleFilterChips.value.length, 0));

const summaryParagraphs = computed(() => splitParagraphs(summaryText.value));
const explanationParagraphs = computed(() => splitParagraphs(explanationText.value));
const answerParagraphs = computed(() => splitParagraphs(answerText.value));

const visibleSummaryParagraphs = computed(() =>
  showFullSummary.value ? summaryParagraphs.value : summaryParagraphs.value.slice(0, collapsedParagraphLimit),
);
const visibleExplanationParagraphs = computed(() =>
  showFullExplanation.value ? explanationParagraphs.value : explanationParagraphs.value.slice(0, collapsedParagraphLimit),
);
const visibleAnswerParagraphs = computed(() =>
  showFullAnswer.value ? answerParagraphs.value : answerParagraphs.value.slice(0, collapsedParagraphLimit),
);

const visibleKeyFindings = computed(() =>
  showAllFindings.value ? keyFindings.value : keyFindings.value.slice(0, collapsedListLimit),
);
const visibleRisks = computed(() => (showAllRisks.value ? risks.value : risks.value.slice(0, collapsedListLimit)));
const visibleHighlightRows = computed(() =>
  showAllHighlights.value ? highlightRows.value : highlightRows.value.slice(0, collapsedListLimit),
);
const visibleAnomalyRows = computed(() =>
  showAllAnomalies.value ? anomalyRows.value : anomalyRows.value.slice(0, collapsedListLimit),
);
const visibleFollowUps = computed(() =>
  showAllFollowUps.value ? followUps.value : followUps.value.slice(0, collapsedListLimit),
);

function splitParagraphs(text: string) {
  return text
    .split(/\n+/)
    .map((item) => item.replace(/^[•-]\s*/, "").trim())
    .filter(Boolean);
}

function formatStructuredItem(value: unknown) {
  if (typeof value === "string") return value;
  if (value && typeof value === "object") {
    return Object.entries(value as Record<string, unknown>)
      .filter(([, item]) => item !== null && item !== undefined && item !== "")
      .map(([key, item]) => `${key}: ${String(item)}`)
      .join(" | ");
  }
  return String(value ?? "");
}

function currentPage() {
  return currentPageKey.value;
}

function updateResultMeta(data: Record<string, unknown>) {
  resultMeta.value = {
    source: String(data.source ?? "fallback"),
    model_name: String(data.model_name ?? "fallback"),
    fallback_in_use: Boolean(data.fallback_in_use),
  };
}

function resetExpansion() {
  showFullSummary.value = false;
  showFullExplanation.value = false;
  showFullAnswer.value = false;
  showAllFindings.value = false;
  showAllRisks.value = false;
  showAllHighlights.value = false;
  showAllAnomalies.value = false;
  showAllFollowUps.value = false;
}

function isFollowUpActive(item: string) {
  return pendingAction.value === "ask" && activeFollowUp.value === item;
}

function beginRequest(action: PendingAction, mode: ResultMode) {
  isLoading.value = true;
  pendingAction.value = action;
  displayError.value = "";
  resultMode.value = mode;
  summaryText.value = "";
  explanationText.value = "";
  answerText.value = "";
  keyFindings.value = [];
  risks.value = [];
  highlightRows.value = [];
  anomalyRows.value = [];
  followUps.value = [];
  resultMeta.value = {
    source: "",
    model_name: "",
    fallback_in_use: false,
  };
  resetExpansion();
}

function finishRequest() {
  isLoading.value = false;
  pendingAction.value = null;
}

function normalizeFollowUps(items: unknown) {
  if (!Array.isArray(items)) return [];
  const seen = new Set<string>();
  const normalized: string[] = [];
  for (const item of items) {
    const value = String(item ?? "").trim();
    if (!value || seen.has(value)) continue;
    seen.add(value);
    normalized.push(value);
    if (normalized.length >= 3) break;
  }
  return normalized;
}

function getAiFriendlyError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    console.error("AI request failed:", error);
    if (error.code === "ECONNABORTED" || String(error.message).toLowerCase().includes("timeout")) {
      return "当前模型响应超时，请缩短问题或稍后重试。";
    }
    return (
      (error.response?.data as { error?: { message?: string } } | undefined)?.error?.message ??
      "AI 请求失败，请稍后重试。"
    );
  }
  if (error instanceof Error) {
    console.error("AI request failed:", error);
    return error.message;
  }
  console.error("AI request failed:", error);
  return "AI 请求失败，请稍后重试。";
}

async function loadSummary() {
  beginRequest("summary", "summary");
  try {
    const response = await aiApi.summarize({
      page: currentPage(),
      filters: filters.filters,
      context_payload: aiContext.context,
    });
    const data = response.data.data;
    summaryText.value = String(data.summary ?? "");
    keyFindings.value = (data.key_findings ?? []).map(formatStructuredItem);
    risks.value = (data.risks ?? []).map((item: unknown) => String(item));
    updateResultMeta(data);
  } catch (error) {
    displayError.value = getAiFriendlyError(error);
  } finally {
    finishRequest();
  }
}

async function explainPrimaryChart() {
  if (!primaryChart.value) return;
  beginRequest("explain", "explain");
  try {
    const response = await aiApi.explainChart({
      page: currentPage(),
      chart_id: primaryChart.value.chart_id,
      chart_title: primaryChart.value.chart_title,
      chart_type: primaryChart.value.chart_type,
      filters: filters.filters,
      chart_payload: primaryChart.value,
    });
    const data = response.data.data;
    explanationText.value = String(data.explanation ?? "");
    highlightRows.value = (data.highlights ?? []).map(formatStructuredItem);
    anomalyRows.value = (data.anomalies ?? []).map(formatStructuredItem);
    updateResultMeta(data);
  } catch (error) {
    displayError.value = getAiFriendlyError(error);
  } finally {
    finishRequest();
  }
}

async function ask() {
  beginRequest("ask", "ask");
  try {
    const response = await aiApi.ask({
      page: currentPage(),
      filters: filters.filters,
      question: question.value,
      visible_widgets: aiContext.context.chartSummaries.map((item) => item.chart_id),
      context_payload: aiContext.context,
    });
    const data = response.data.data;
    answerText.value = String(data.answer ?? "");
    followUps.value = normalizeFollowUps(data.follow_ups);
    updateResultMeta(data);
  } catch (error) {
    displayError.value = getAiFriendlyError(error);
  } finally {
    activeFollowUp.value = "";
    finishRequest();
  }
}

function runFollowUp(item: string) {
  if (isLoading.value) return;
  activeFollowUp.value = item;
  question.value = item;
  void ask();
}
</script>

<style scoped>
.drawer {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  gap: 14px;
  height: 100%;
  min-height: 0;
  overflow: hidden;
  padding: var(--panel-pad-sm);
}

.drawer-top,
.drawer-bottom {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.drawer-main {
  min-height: 0;
  overflow-y: auto;
  padding-right: 4px;
}

.drawer-main::-webkit-scrollbar {
  width: 6px;
}

.drawer-main::-webkit-scrollbar-thumb {
  border-radius: var(--radius-pill);
  background: rgba(148, 163, 184, 0.55);
}

.drawer-header,
.compact-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}

.drawer-title {
  display: grid;
  gap: 6px;
}

.eyebrow {
  margin: 0;
  text-transform: uppercase;
  letter-spacing: 0.14em;
  color: var(--primary);
  font-size: var(--text-xs);
  font-weight: 600;
}

.status-tags,
.chip-list,
.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.context-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.context-card,
.compact-card,
.result-card,
.sub-card,
.action-card {
  border-radius: var(--radius-md);
  border: 1px solid rgba(148, 163, 184, 0.16);
  transition:
    border-color 180ms ease,
    background-color 180ms ease,
    box-shadow 180ms ease;
}

.context-card,
.compact-card,
.action-card {
  padding: 12px;
}

.context-card {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.94), rgba(247, 250, 252, 0.94));
}

.compact-card {
  background: var(--surface-subtle);
}

.scope-card {
  background: linear-gradient(180deg, rgba(14, 116, 144, 0.06), rgba(240, 249, 255, 0.9));
}

.result-card {
  padding: 14px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.96), rgba(249, 251, 253, 0.96));
}

.sub-card {
  padding: 12px;
  margin-top: 10px;
  background: rgba(255, 255, 255, 0.78);
}

.action-card {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.94), rgba(247, 250, 252, 0.96));
}

.drawer h3,
.compact-head h4,
.result-block h5,
.sub-card h5,
.error-title {
  margin: 0;
}

.result-head {
  margin-bottom: 10px;
}

.compact-text,
.status-note,
.rich-text p,
.bullet-list li {
  line-height: 1.55;
}

.compact-text,
.status-note {
  margin: 6px 0 0;
  color: var(--muted);
  font-size: var(--text-sm);
}

.warning-note {
  color: #92400e;
}

.loading-state,
.error-state {
  padding: 8px 0 4px;
}

.loading-state,
.error-state,
.status-note {
  line-height: 1.6;
}

.error-state {
  padding: 14px;
  border-radius: var(--radius-md);
  background: rgba(220, 38, 38, 0.06);
  border: 1px solid rgba(220, 38, 38, 0.12);
}

.compact-chip-list {
  margin-top: 8px;
}

.filter-chip,
.follow-up-chip {
  display: inline-flex;
  align-items: center;
  padding: 6px 9px;
  border-radius: var(--radius-pill);
  border: 1px solid rgba(15, 118, 110, 0.14);
  background: rgba(255, 255, 255, 0.94);
  color: #155e75;
  font-size: var(--text-xs);
  line-height: 1.25;
}

.follow-up-chip {
  cursor: pointer;
  transition:
    border-color 180ms ease,
    background-color 180ms ease,
    color 180ms ease,
    box-shadow 180ms ease,
    transform 180ms ease;
}

.follow-up-chip:hover:not(:disabled) {
  border-color: rgba(37, 99, 235, 0.28);
  background: rgba(239, 246, 255, 0.96);
  color: #1d4ed8;
}

.follow-up-chip:focus-visible {
  outline: none;
  border-color: rgba(37, 99, 235, 0.36);
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.16);
}

.follow-up-chip:disabled {
  cursor: wait;
  opacity: 0.72;
}

.follow-up-chip--active {
  border-color: rgba(37, 99, 235, 0.32);
  background: rgba(219, 234, 254, 0.98);
  color: #1d4ed8;
  box-shadow: 0 10px 20px rgba(37, 99, 235, 0.08);
}

.result-block {
  margin-bottom: 8px;
}

.rich-text p {
  margin: 0 0 8px;
  color: var(--text);
}

.rich-text p:last-child {
  margin-bottom: 0;
}

.bullet-list {
  margin: 8px 0 0;
  padding-left: 18px;
  color: var(--text-soft);
}

.bullet-list li {
  margin-bottom: 6px;
}

.text-toggle {
  padding: 0;
  border: 0;
  background: transparent;
  color: #2563eb;
  font-size: var(--text-xs);
  cursor: pointer;
}

.action-card .actions {
  margin-top: 10px;
}

.actions :deep(.el-button.is-loading),
.actions :deep(.el-button.is-disabled) {
  opacity: 0.76;
}

@media (max-width: 1024px) {
  .drawer {
    height: auto;
    max-height: none;
  }

  .drawer-main {
    max-height: 480px;
  }

  .drawer-header,
  .compact-head {
    gap: 8px;
  }
}

@media (max-width: 768px) {
  .context-grid {
    grid-template-columns: 1fr;
  }

  .drawer {
    gap: 12px;
  }

  .drawer-header,
  .compact-head {
    flex-direction: column;
  }

  .actions {
    flex-direction: column;
  }

  .actions :deep(.el-button) {
    width: 100%;
  }
}
</style>
