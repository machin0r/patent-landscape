const BASE = "/api";

async function fetchJSON<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || "Request failed");
  }
  return res.json();
}

export interface SearchRequest {
  query: string;
  cpc_code?: string;
  date_from?: string;
  date_to?: string;
  max_results?: number;
}

export interface SearchResponse {
  status: string;
  patent_count: number;
  cluster_count: number;
  noise_count: number;
}

export interface ScatterPoint {
  id: string;
  x: number;
  y: number;
  title: string;
  assignee: string;
  assignees: string[];
  filing_year: number | null;
  filing_date: string | null;
  cpc_group: string | null;
  cpc_codes: string[];
  cluster_id: number;
  cluster_label: string;
  abstract: string;
  is_cross_domain: boolean;
}

export interface ClusterInfo {
  display_label: string;
  keywords: string[];
  cpc_group: string | null;
}

export interface ScatterData {
  points: ScatterPoint[];
  clusters: Record<number, ClusterInfo>;
  neighbours: Record<string, string[]>;
}

export interface ClusterSummary {
  id: number;
  label: string;
  cpc_group: string | null;
  keywords: string[];
  patent_count: number;
  top_assignees: string[];
  earliest: string | null;
  latest: string | null;
}

export interface AssigneeSummary {
  assignee: string;
  patent_count: number;
  primary_group: string;
  top_groups: string[];
  earliest_filing: string | null;
  latest_filing: string | null;
}

export interface WhitespaceNode {
  id: string;
  count: number;
  density: string;
  section: string;
}

export interface WhitespaceLink {
  source: string;
  target: string;
  weight: number;
}

function epoHeaders(): Record<string, string> {
  const key = sessionStorage.getItem("epo_key");
  const secret = sessionStorage.getItem("epo_secret");
  if (key && secret) {
    return { "X-EPO-Key": key, "X-EPO-Secret": secret };
  }
  return {};
}

export const api = {
  search: (req: SearchRequest) =>
    fetchJSON<SearchResponse>("/search", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...epoHeaders() },
      body: JSON.stringify(req),
    }),
  scatter: () => fetchJSON<ScatterData>("/scatter"),
  timeline: () =>
    fetchJSON<{
      by_cpc: Record<string, Record<string, number>>;
      by_cluster: Record<string, Record<string, number>>;
    }>("/timeline"),
  assignees: () => fetchJSON<{ assignees: AssigneeSummary[] }>("/assignees"),
  assigneeDetail: (name: string) =>
    fetchJSON<any>(`/assignees/${encodeURIComponent(name)}`),
  whitespace: (level?: string) =>
    fetchJSON<{ nodes: WhitespaceNode[]; links: WhitespaceLink[] }>(
      `/whitespace${level ? `?level=${level}` : ""}`
    ),
  clusters: () =>
    fetchJSON<{ clusters: ClusterSummary[]; noise_count: number }>("/clusters"),
  crossdomain: () => fetchJSON<{ mismatches: any[] }>("/clusters/crossdomain"),
  patents: () => fetchJSON<{ patents: any[] }>("/patents"),
  patent: (id: string) => fetchJSON<any>(`/patents/${encodeURIComponent(id)}`),
  presets: () => fetchJSON<string[]>("/presets"),
  loadPreset: (name: string) =>
    fetchJSON<SearchResponse>("/presets/" + encodeURIComponent(name), { method: "POST" }),
};
