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

export interface FilterParams {
  clusters?: number[];
  assignees?: string[];
  cpcGroups?: string[];
  countries?: string[];
}

function buildFilterQuery(filters?: FilterParams): string {
  if (!filters) return "";
  const params = new URLSearchParams();
  if (filters.clusters?.length) params.set("clusters", filters.clusters.join(","));
  if (filters.assignees?.length) params.set("assignees", filters.assignees.join(","));
  if (filters.cpcGroups?.length) params.set("cpc_groups", filters.cpcGroups.join(","));
  if (filters.countries?.length) params.set("countries", filters.countries.join(","));
  const qs = params.toString();
  return qs ? `?${qs}` : "";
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
  timeline: (filters?: FilterParams) =>
    fetchJSON<{
      by_cpc: Record<string, Record<string, number>>;
      by_cluster: Record<string, Record<string, number>>;
    }>(`/timeline${buildFilterQuery(filters)}`),
  assignees: () => fetchJSON<{ assignees: AssigneeSummary[] }>("/assignees"),
  assigneeDetail: (name: string) =>
    fetchJSON<any>(`/assignees/${encodeURIComponent(name)}`),
  whitespace: (level?: string, filters?: FilterParams) => {
    const params = new URLSearchParams();
    if (level) params.set("level", level);
    if (filters) {
      const fp = buildFilterQuery(filters);
      // merge filter params
      const filterParams = new URLSearchParams(fp.slice(1));
      filterParams.forEach((v, k) => params.set(k, v));
    }
    const qs = params.toString();
    return fetchJSON<{ nodes: WhitespaceNode[]; links: WhitespaceLink[] }>(
      `/whitespace${qs ? `?${qs}` : ""}`
    );
  },
  clusters: () =>
    fetchJSON<{ clusters: ClusterSummary[]; noise_count: number }>("/clusters"),
  crossdomain: () => fetchJSON<{ mismatches: any[] }>("/clusters/crossdomain"),
  patents: () => fetchJSON<{ patents: any[] }>("/patents"),
  patent: (id: string) => fetchJSON<any>(`/patents/${encodeURIComponent(id)}`),
  presets: () => fetchJSON<string[]>("/presets"),
  loadPreset: (name: string) =>
    fetchJSON<SearchResponse>("/presets/" + encodeURIComponent(name), { method: "POST" }),
};
