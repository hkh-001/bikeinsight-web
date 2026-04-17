import apiClient from "./client";

const AI_REQUEST_TIMEOUT_MS = 90000;

export const aiApi = {
  ask(payload: Record<string, unknown>) {
    return apiClient.post("/api/ai/ask", payload, { timeout: AI_REQUEST_TIMEOUT_MS });
  },
  summarize(payload: Record<string, unknown>) {
    return apiClient.post("/api/ai/summary", payload, { timeout: AI_REQUEST_TIMEOUT_MS });
  },
  explainChart(payload: Record<string, unknown>) {
    return apiClient.post("/api/ai/explain-chart", payload, { timeout: AI_REQUEST_TIMEOUT_MS });
  },
};
