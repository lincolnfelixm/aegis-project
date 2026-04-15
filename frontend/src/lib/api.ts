/**
 * API client for the SOC AI Toolkit backend.
 */

const API_BASE = "/api/v1";

async function request<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = endpoint.startsWith("/api") ? endpoint : `${API_BASE}${endpoint}`;
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    const detail = error.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((d: { msg?: string }) => d.msg || JSON.stringify(d)).join("; ")
          : `Request failed: ${response.status}`;
    throw new Error(message);
  }

  if (response.status === 204) return undefined as T;
  return response.json();
}

// --- Triage ---
export const triageApi = {
  createAlert: (data: { raw_data: Record<string, unknown>; source?: string; title?: string }) =>
    request("/triage/alerts", { method: "POST", body: JSON.stringify(data) }),

  createAndTriage: (data: { raw_data: Record<string, unknown>; source?: string; title?: string }) =>
    request("/triage/alerts/triage", { method: "POST", body: JSON.stringify(data) }),

  runTriage: (alertId: string) =>
    request(`/triage/alerts/${alertId}/triage`, { method: "POST" }),

  listAlerts: (limit = 50, offset = 0) =>
    request(`/triage/alerts?limit=${limit}&offset=${offset}`),

  getAlert: (alertId: string) =>
    request(`/triage/alerts/${alertId}`),

  submitFeedback: (triageId: string, feedback: "agree" | "disagree") =>
    request(`/triage/results/${triageId}/feedback`, {
      method: "PATCH",
      body: JSON.stringify({ feedback }),
    }),
};

// --- IoC ---
export const iocApi = {
  enrich: (value: string, type?: string) =>
    request("/ioc/enrich", { method: "POST", body: JSON.stringify({ value, type }) }),

  enrichBulk: (indicators: Array<{ value: string; type?: string }>) =>
    request("/ioc/enrich/bulk", { method: "POST", body: JSON.stringify({ indicators }) }),
};

// --- Rules ---
export const rulesApi = {
  generate: (data: { description: string; formats?: string[]; severity?: string; mitre_techniques?: string[] }) =>
    request("/rules/generate", { method: "POST", body: JSON.stringify(data) }),

  list: (limit = 50, offset = 0) =>
    request(`/rules/?limit=${limit}&offset=${offset}`),

  delete: (ruleId: string) =>
    request(`/rules/${ruleId}`, { method: "DELETE" }),
};

// --- MITRE ATT&CK ---
export const mitreApi = {
  map: (description: string) =>
    request("/mitre/map", { method: "POST", body: JSON.stringify({ description }) }),

  tactics: () => request("/mitre/tactics"),
};

// --- Log Parser ---
export const logsApi = {
  parse: (raw_log: string, format_hint?: string) =>
    request("/logs/parse", { method: "POST", body: JSON.stringify({ raw_log, format_hint }) }),
};

// --- Reports ---
export const reportsApi = {
  generate: (data: { template_type: string; data: Record<string, unknown>; title: string; output_format?: string }) =>
    request("/reports/generate", { method: "POST", body: JSON.stringify(data) }),

  templates: () => request("/reports/templates"),
};

// --- Playbooks ---
export const playbooksApi = {
  generate: (data: { title: string; category?: string; description: string }) =>
    request("/playbooks/generate", { method: "POST", body: JSON.stringify(data) }),

  templates: () => request("/playbooks/templates"),
};

// --- Severity ---
export const severityApi = {
  classify: (data: {
    alert_source: string;
    alert_type: string;
    affected_assets?: string[];
    asset_criticality?: string;
    data_sensitivity?: string;
    user_context?: string;
    time_of_day?: string;
  }) => request("/severity/classify", { method: "POST", body: JSON.stringify(data) }),
};

// --- Settings ---
export const settingsApi = {
  getApiKeys: () => request("/settings/api-keys"),

  updateApiKeys: (keys: Record<string, string>) =>
    request("/settings/api-keys", { method: "PUT", body: JSON.stringify({ keys }) }),

  getCloudProvider: () =>
    request<{ active: string; options: Array<{ id: string; name: string; description: string }> }>("/settings/cloud-provider"),

  setCloudProvider: (provider: string) =>
    request("/settings/cloud-provider", { method: "PUT", body: JSON.stringify({ provider }) }),
};

// --- Health & Dashboard ---
export const healthApi = {
  check: () => fetch("/health").then(r => r.json()) as Promise<HealthStatus>,
  metrics: () => request<DashboardMetrics>("/dashboard/metrics"),
};

// --- Types for API responses ---
interface HealthStatus {
  status: string;
  environment: string;
  ai: {
    routing_strategy: string;
    active_cloud_provider: string;
    ollama: { available: boolean; model: string; base_url: string };
    anthropic: { configured: boolean; model: string };
    openai: { configured: boolean; model: string };
    gemini: { configured: boolean; model: string };
  };
}

interface DashboardMetrics {
  alerts_submitted: number;
  triages_completed: number;
  iocs_enriched: number;
  rules_created: number;
  feedback: { agree: number; disagree: number };
}
