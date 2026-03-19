export const CLUSTER_COLORS = [
  "#3b82f6", // electric blue
  "#f43f5e", // hot coral
  "#22c55e", // acid green
  "#f59e0b", // amber
  "#a855f7", // violet
  "#06b6d4", // cyan
  "#ec4899", // rose
  "#14b8a6", // teal
  "#f97316", // orange
  "#6366f1", // indigo
  "#84cc16", // lime
  "#d946ef", // fuchsia
];

export function getClusterColor(id: number): string {
  if (id === -1) return "#333340";
  const idx = ((id % CLUSTER_COLORS.length) + CLUSTER_COLORS.length) % CLUSTER_COLORS.length;
  return CLUSTER_COLORS[idx];
}

/** Deterministic string → palette colour. Used for CPC chips, assignee accents. */
export function groupColor(str: string): string {
  let h = 0;
  for (const c of str) h = ((h << 5) - h + c.charCodeAt(0)) | 0;
  return CLUSTER_COLORS[Math.abs(h) % CLUSTER_COLORS.length];
}

export function hexToRgba(hex: string, alpha: number): string {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r},${g},${b},${alpha})`;
}
