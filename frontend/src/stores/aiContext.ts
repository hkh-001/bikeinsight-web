import { defineStore } from "pinia";

export interface AiChartSummary {
  chart_id: string;
  chart_title: string;
  chart_type: string;
  summary: string;
  highlights?: Array<Record<string, unknown>>;
  anomalies?: Array<Record<string, unknown>>;
}

export interface AiPageContext {
  page: string;
  pageTitle: string;
  pageSummary: string[];
  chartSummaries: AiChartSummary[];
  priorityEntities: Array<Record<string, unknown>>;
  pageMetrics: Record<string, unknown>;
  selectedEntity: Record<string, unknown> | null;
}

const defaultContext = (): AiPageContext => ({
  page: "dashboard",
  pageTitle: "总览 Dashboard",
  pageSummary: [],
  chartSummaries: [],
  priorityEntities: [],
  pageMetrics: {},
  selectedEntity: null,
});

export const useAiContextStore = defineStore("ai-context", {
  state: () => ({
    context: defaultContext(),
  }),
  actions: {
    setContext(next: Partial<AiPageContext>) {
      this.context = {
        ...this.context,
        ...next,
        chartSummaries: next.chartSummaries ?? this.context.chartSummaries,
        pageSummary: next.pageSummary ?? this.context.pageSummary,
        priorityEntities: next.priorityEntities ?? this.context.priorityEntities,
        pageMetrics: next.pageMetrics ?? this.context.pageMetrics,
        selectedEntity: next.selectedEntity ?? this.context.selectedEntity,
      };
    },
    resetContext(page: string, pageTitle: string) {
      this.context = {
        ...defaultContext(),
        page,
        pageTitle,
      };
    },
  },
});
