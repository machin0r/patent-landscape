import { useQuery } from "@tanstack/react-query";
import Plot from "../utils/Plot";
import { useMemo, useCallback, useRef } from "react";
import { api } from "../api/client";
import { usePatentStore } from "../stores/usePatentStore";
import { CLUSTER_COLORS, getClusterColor, hexToRgba } from "../utils/colors";

// ─── Helpers ───────────────────────────────────────────────────────────────

/** Pivot {year: {group: count}} into per-group series, sorted by total count desc. */
function pivotSeries(
  data: Record<string, Record<string, number>>,
  maxGroups = 12
): { group: string; years: number[]; counts: number[] }[] {
  // Collect all years and groups
  const allYears = Object.keys(data)
    .map(Number)
    .sort((a, b) => a - b);

  const totals = new Map<string, number>();
  for (const yearData of Object.values(data)) {
    for (const [group, count] of Object.entries(yearData)) {
      totals.set(group, (totals.get(group) ?? 0) + count);
    }
  }

  // Top groups by total count, rest collapsed into "Other"
  const sorted = [...totals.entries()].sort((a, b) => b[1] - a[1]);
  const topGroups = sorted.slice(0, maxGroups).map(([g]) => g);
  const otherGroups = new Set(sorted.slice(maxGroups).map(([g]) => g));
  const hasOther = otherGroups.size > 0;

  const series: { group: string; years: number[]; counts: number[] }[] = topGroups.map(
    (group) => ({
      group,
      years: allYears,
      counts: allYears.map((yr) => data[String(yr)]?.[group] ?? 0),
    })
  );

  if (hasOther) {
    series.push({
      group: "Other",
      years: allYears,
      counts: allYears.map((yr) => {
        let sum = 0;
        for (const g of otherGroups) sum += data[String(yr)]?.[g] ?? 0;
        return sum;
      }),
    });
  }

  return series;
}

// ─── Main component ────────────────────────────────────────────────────────

export function Timeline() {
  const hasData = usePatentStore((s) => s.hasData);
  const timelineMode = usePatentStore((s) => s.timelineMode);
  const setTimelineMode = usePatentStore((s) => s.setTimelineMode);
  const yearRange = usePatentStore((s) => s.yearRange);
  const setYearRange = usePatentStore((s) => s.setYearRange);
  const selectedClusters = usePatentStore((s) => s.selectedClusters);
  const selectedAssignees = usePatentStore((s) => s.selectedAssignees);
  const selectedCpcGroups = usePatentStore((s) => s.selectedCpcGroups);
  const selectedCountries = usePatentStore((s) => s.selectedCountries);

  // Track whether the relayout came from us to avoid feedback loops
  const suppressRelayout = useRef(false);

  const filters = useMemo(() => ({
    clusters: selectedClusters,
    assignees: selectedAssignees,
    cpcGroups: selectedCpcGroups,
    countries: selectedCountries,
  }), [selectedClusters, selectedAssignees, selectedCpcGroups, selectedCountries]);

  const { data: timelineData, isLoading } = useQuery({
    queryKey: ["timeline", filters],
    queryFn: () => api.timeline(filters),
    enabled: hasData,
    retry: false,
    staleTime: Infinity,
  });

  // Cluster color map: display_label → color
  const { data: clusterData } = useQuery({
    queryKey: ["clusters"],
    queryFn: api.clusters,
    enabled: hasData,
    retry: false,
    staleTime: Infinity,
  });

  const clusterColorMap = useMemo(() => {
    const map = new Map<string, string>();
    if (clusterData) {
      for (const c of clusterData.clusters) {
        map.set(c.label, getClusterColor(c.id));
      }
    }
    return map;
  }, [clusterData]);

  // ── Build traces ──────────────────────────────────────────────────────
  const traces = useMemo(() => {
    if (!timelineData) return [];

    const raw =
      timelineMode === "cluster" ? timelineData.by_cluster : timelineData.by_cpc;

    const series = pivotSeries(raw, 12);

    return series.map((s, idx) => {
      let color: string;
      if (timelineMode === "cluster") {
        color = clusterColorMap.get(s.group) ?? CLUSTER_COLORS[idx % CLUSTER_COLORS.length];
      } else {
        // CPC: assign colours by frequency rank
        color = s.group === "Other" ? "#444455" : CLUSTER_COLORS[idx % CLUSTER_COLORS.length];
      }

      return {
        type: "scatter",
        mode: "lines",
        name: s.group,
        x: s.years,
        y: s.counts,
        stackgroup: "one",
        line: { color, width: 1.5 },
        fillcolor: hexToRgba(color, 0.4),
        hovertemplate: `<b>${s.group}</b><br>%{x}: %{y} patents<extra></extra>`,
      };
    });
  }, [timelineData, timelineMode, clusterColorMap]);

  // ── Year range shape overlay ──────────────────────────────────────────
  const shapes = useMemo(() => {
    if (!yearRange) return [];
    return [
      {
        type: "rect",
        xref: "x",
        yref: "paper",
        x0: yearRange[0] - 0.5,
        x1: yearRange[1] + 0.5,
        y0: 0,
        y1: 1,
        fillcolor: "rgba(255,255,255,0.04)",
        line: { color: "rgba(255,255,255,0.15)", width: 1 },
      },
    ];
  }, [yearRange]);

  // ── Layout ────────────────────────────────────────────────────────────
  const layout = useMemo(
    () => ({
      paper_bgcolor: "transparent",
      plot_bgcolor: "transparent",
      margin: { l: 32, r: 8, t: 4, b: 28 },
      showlegend: false,
      dragmode: "zoom" as const,
      hovermode: "x unified" as const,
      hoverlabel: {
        bgcolor: "#1a1a26",
        bordercolor: "#2a2a3a",
        font: { family: "IBM Plex Sans, sans-serif", size: 11, color: "#e4e4ed" },
        namelength: 24,
      },
      font: { color: "#e4e4ed" },
      xaxis: {
        showgrid: false,
        zeroline: false,
        color: "#55556a",
        tickfont: { family: "IBM Plex Mono, monospace", size: 10, color: "#55556a" },
        tickformat: "d",
        linecolor: "var(--border-subtle)",
        ticks: "outside",
        ticklen: 3,
        tickcolor: "#2a2a3a",
      },
      yaxis: {
        showgrid: true,
        gridcolor: "rgba(42,42,58,0.8)",
        zeroline: false,
        color: "#55556a",
        tickfont: { family: "IBM Plex Mono, monospace", size: 9, color: "#55556a" },
        ticks: "outside",
        ticklen: 3,
        tickcolor: "#2a2a3a",
      },
      shapes,
      uirevision: timelineMode, // reset zoom only when mode switches
    }),
    [shapes, timelineMode]
  );

  // ── Brush/zoom → year range ───────────────────────────────────────────
  const handleRelayout = useCallback(
    (e: any) => {
      if (suppressRelayout.current) {
        suppressRelayout.current = false;
        return;
      }

      const r0 = e["xaxis.range[0]"];
      const r1 = e["xaxis.range[1]"];

      if (r0 !== undefined && r1 !== undefined) {
        const y0 = Math.round(Number(r0));
        const y1 = Math.round(Number(r1));
        if (y0 !== y1) {
          setYearRange([Math.min(y0, y1), Math.max(y0, y1)]);
        }
      } else if (e["xaxis.autorange"] === true) {
        setYearRange(null);
      }
    },
    [setYearRange]
  );

  // ── Render ────────────────────────────────────────────────────────────
  if (!hasData) return null;

  return (
    <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column" }}>
      {/* Header */}
      <div
        style={{
          flexShrink: 0,
          display: "flex",
          alignItems: "center",
          gap: "10px",
          padding: "0 10px",
          height: 32,
          borderBottom: "1px solid var(--border-subtle)",
        }}
      >
        <span
          style={{
            fontSize: "0.6875rem",
            fontFamily: "var(--font-mono)",
            color: "var(--text-muted)",
            textTransform: "uppercase",
            letterSpacing: "0.06em",
          }}
        >
          Filing Timeline
        </span>

        {/* Mode toggle */}
        <div
          style={{
            display: "flex",
            gap: 1,
            background: "var(--bg-surface)",
            borderRadius: "var(--radius-sm)",
            padding: 2,
            border: "1px solid var(--border-default)",
          }}
        >
          {(["cpc", "cluster"] as const).map((mode) => (
            <button
              key={mode}
              onClick={() => setTimelineMode(mode)}
              style={{
                padding: "2px 8px",
                fontSize: "0.625rem",
                fontFamily: "var(--font-mono)",
                background: timelineMode === mode ? "var(--bg-elevated)" : "transparent",
                border: "none",
                borderRadius: 3,
                color: timelineMode === mode ? "var(--text-primary)" : "var(--text-muted)",
                cursor: "pointer",
                transition: "all 0.15s",
                textTransform: "uppercase",
                letterSpacing: "0.04em",
              }}
            >
              {mode === "cpc" ? "CPC" : "Cluster"}
            </button>
          ))}
        </div>

        {/* Active year range indicator + clear */}
        {yearRange && (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "6px",
              marginLeft: "auto",
            }}
          >
            <span
              style={{
                fontSize: "0.6875rem",
                fontFamily: "var(--font-mono)",
                color: "var(--text-secondary)",
              }}
            >
              {yearRange[0]}–{yearRange[1]}
            </span>
            <button
              onClick={() => setYearRange(null)}
              style={{
                background: "none",
                border: "none",
                color: "var(--text-muted)",
                cursor: "pointer",
                fontSize: "0.875rem",
                lineHeight: 1,
                padding: "0 2px",
              }}
              title="Clear year filter"
            >
              ×
            </button>
          </div>
        )}
      </div>

      {/* Plot area */}
      <div style={{ flex: 1, minHeight: 0 }}>
        {isLoading ? (
          <div style={centreStyle}>
            <Spinner />
            <span>Loading timeline…</span>
          </div>
        ) : !traces.length ? (
          <div style={centreStyle}>
            <span style={{ opacity: 0.4 }}>No timeline data</span>
          </div>
        ) : (
          <Plot
            data={traces as any}
            layout={layout as any}
            config={{ displayModeBar: false, scrollZoom: false }}
            style={{ width: "100%", height: "100%" }}
            useResizeHandler
            onRelayout={handleRelayout}
          />
        )}
      </div>
    </div>
  );
}

// ─── Shared UI ─────────────────────────────────────────────────────────────

const centreStyle: React.CSSProperties = {
  width: "100%",
  height: "100%",
  display: "flex",
  flexDirection: "column",
  alignItems: "center",
  justifyContent: "center",
  gap: "10px",
  color: "var(--text-muted)",
  fontFamily: "var(--font-mono)",
  fontSize: "0.8125rem",
};

function Spinner() {
  return (
    <div
      style={{
        width: 18,
        height: 18,
        border: "2px solid var(--border-default)",
        borderTopColor: "var(--cluster-0)",
        borderRadius: "50%",
        animation: "spin 0.8s linear infinite",
      }}
    />
  );
}
