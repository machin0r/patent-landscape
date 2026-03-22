import { useQuery } from "@tanstack/react-query";
import Plot from "../utils/Plot";
import { useMemo, useCallback } from "react";
import { api } from "../api/client";
import type { ScatterPoint } from "../api/client";
import { usePatentStore } from "../stores/usePatentStore";
import { CLUSTER_COLORS, getClusterColor, hexToRgba } from "../utils/colors";

// ─── Hover tooltip template ────────────────────────────────────────────────
// customdata layout per point: [id, title, assignee, filing_date, cluster_label]
const HOVER_TEMPLATE =
  "<b style='font-size:13px'>%{customdata[1]}</b><br>" +
  "<span style='color:#8888a0'>%{customdata[2]}</span><br>" +
  "<span style='color:#8888a0'>%{customdata[3]}</span><br>" +
  "<span style='color:#55556a; font-size:11px'>%{customdata[4]}</span>" +
  "<extra></extra>";

function makeCustomdata(p: ScatterPoint) {
  return [p.id, p.title, p.assignee, p.filing_date ?? "—", p.cluster_label];
}

// ─── Main component ────────────────────────────────────────────────────────
export function ScatterPlot() {
  const hasData = usePatentStore((s) => s.hasData);
  const clusterCount = usePatentStore((s) => s.clusterCount);
  const colorMode = usePatentStore((s) => s.colorMode);
  const setColorMode = usePatentStore((s) => s.setColorMode);
  const selectedClusters = usePatentStore((s) => s.selectedClusters);
  const selectedAssignees = usePatentStore((s) => s.selectedAssignees);
  const selectedCpcGroups = usePatentStore((s) => s.selectedCpcGroups);
  const selectedCountries = usePatentStore((s) => s.selectedCountries);
  const yearRange = usePatentStore((s) => s.yearRange);
  const selectedPatentId = usePatentStore((s) => s.selectedPatentId);
  const hoveredPatentId = usePatentStore((s) => s.hoveredPatentId);
  const setSelectedPatent = usePatentStore((s) => s.setSelectedPatent);
  const setHoveredPatent = usePatentStore((s) => s.setHoveredPatent);
  const hoveredAssignee = usePatentStore((s) => s.hoveredAssignee);
  const setSelectedClusters = usePatentStore((s) => s.setSelectedClusters);
  const toggleCluster = usePatentStore((s) => s.toggleCluster);
  const toggleAssignee = usePatentStore((s) => s.toggleAssignee);
  const setSelectedCpcGroups = usePatentStore((s) => s.setSelectedCpcGroups);
  const setShowCrossDomain = usePatentStore((s) => s.setShowCrossDomain);

  const { data, isLoading } = useQuery({
    queryKey: ["scatter"],
    queryFn: api.scatter,
    enabled: hasData,
    retry: false,
    staleTime: Infinity,
  });

  // ── Filter helpers ──────────────────────────────────────────────────────
  const hasActiveFilter =
    selectedClusters.length > 0 ||
    selectedAssignees.length > 0 ||
    selectedCpcGroups.length > 0 ||
    selectedCountries.length > 0 ||
    yearRange !== null;

  function pointOpacity(p: ScatterPoint, base = 1, neighbourIds?: Set<string>): number {
    // Neighbours of the active patent bypass all dimming
    if (neighbourIds?.has(p.id)) return base;
    // Assignee card hover takes priority — temporarily highlights that assignee
    if (hoveredAssignee) {
      return p.assignee === hoveredAssignee ? base : 0.08;
    }
    if (!hasActiveFilter) return base;
    if (selectedClusters.length && !selectedClusters.includes(p.cluster_id)) return 0.05;
    if (selectedAssignees.length && !selectedAssignees.includes(p.assignee)) return 0.05;
    if (selectedCpcGroups.length && p.cpc_group && !selectedCpcGroups.includes(p.cpc_group))
      return 0.05;
    if (selectedCountries.length && !selectedCountries.includes(p.id.substring(0, 2))) return 0.05;
    if (yearRange && p.filing_year) {
      if (p.filing_year < yearRange[0] || p.filing_year > yearRange[1]) return 0.05;
    }
    return base;
  }

  function pointSize(p: ScatterPoint, neighbourIds: Set<string>): number {
    if (p.id === selectedPatentId) return 12;
    if (neighbourIds.has(p.id)) return 10;
    return 7;
  }

  // ── Traces ──────────────────────────────────────────────────────────────
  const traces = useMemo(() => {
    if (!data) return [];
    const { points, clusters } = data;
    const result: any[] = [];

    // Neighbour highlight set — the active patent's nearest neighbours
    const activeId = hoveredPatentId ?? selectedPatentId;
    const neighbourIds = new Set<string>(activeId ? (data.neighbours[activeId] ?? []) : []);

    if (colorMode === "cluster") {
      // Group by cluster_id
      const groups = new Map<number, ScatterPoint[]>();
      for (const p of points) {
        if (!groups.has(p.cluster_id)) groups.set(p.cluster_id, []);
        groups.get(p.cluster_id)!.push(p);
      }

      // Noise trace (x markers, always rendered first / behind)
      const noisePoints = groups.get(-1) ?? [];
      if (noisePoints.length) {
        result.push({
          type: "scatter",
          mode: "markers",
          name: "Unclustered",
          x: noisePoints.map((p) => p.x),
          y: noisePoints.map((p) => p.y),
          customdata: noisePoints.map(makeCustomdata),
          hovertemplate: HOVER_TEMPLATE,
          marker: {
            symbol: "x",
            size: noisePoints.map((p) => (neighbourIds.has(p.id) ? 8 : 5)),
            color: noisePoints.map((p) => hexToRgba("#333340", pointOpacity(p, 0.3, neighbourIds))),
          },
          showlegend: false,
        });
      }

      // One trace per cluster
      const clusterIds = [...groups.keys()].filter((id) => id !== -1).sort((a, b) => a - b);
      for (const clusterId of clusterIds) {
        const pts = groups.get(clusterId)!;
        const color = getClusterColor(clusterId);
        result.push({
          type: "scatter",
          mode: "markers",
          name: clusters[clusterId]?.display_label ?? `Cluster ${clusterId}`,
          x: pts.map((p) => p.x),
          y: pts.map((p) => p.y),
          customdata: pts.map(makeCustomdata),
          hovertemplate: HOVER_TEMPLATE,
          marker: {
            color: pts.map((p) => hexToRgba(color, pointOpacity(p, 1, neighbourIds))),
            size: pts.map((p) => pointSize(p, neighbourIds)),
            line: {
              // Selected patent → bright white ring; neighbour → faint ring; cross-domain → subtle white ring
              color: pts.map((p) =>
                p.id === selectedPatentId
                  ? "#ffffff"
                  : neighbourIds.has(p.id)
                  ? "rgba(255,255,255,0.5)"
                  : p.is_cross_domain
                  ? "rgba(255,255,255,0.65)"
                  : "transparent"
              ),
              width: pts.map((p) =>
                p.id === selectedPatentId
                  ? 2.5
                  : neighbourIds.has(p.id)
                  ? 1.5
                  : p.is_cross_domain
                  ? 1.5
                  : 0
              ),
            },
          },
          showlegend: false,
        });
      }

      // Centroid text labels — separate trace, mode:"text", no hover
      const cx: number[] = [];
      const cy: number[] = [];
      const ct: string[] = [];
      const cc: string[] = [];
      for (const clusterId of clusterIds) {
        const pts = groups.get(clusterId)!;
        cx.push(pts.reduce((s, p) => s + p.x, 0) / pts.length);
        cy.push(pts.reduce((s, p) => s + p.y, 0) / pts.length);
        const label = clusters[clusterId]?.display_label ?? `Cluster ${clusterId}`;
        ct.push(label.length > 30 ? label.slice(0, 28) + "…" : label);
        cc.push(hexToRgba(getClusterColor(clusterId), 0.7));
      }
      if (cx.length) {
        result.push({
          type: "scatter",
          mode: "text",
          x: cx,
          y: cy,
          text: ct,
          textfont: { family: "IBM Plex Mono, monospace", size: 11, color: cc },
          hoverinfo: "none",
          showlegend: false,
        });
      }
    } else if (colorMode === "cpc_group") {
      const groups = new Map<string, ScatterPoint[]>();
      for (const p of points) {
        const key = p.cpc_group ?? "Unknown";
        if (!groups.has(key)) groups.set(key, []);
        groups.get(key)!.push(p);
      }
      [...groups.entries()]
        .sort((a, b) => b[1].length - a[1].length)
        .forEach(([key, pts], idx) => {
          const color = CLUSTER_COLORS[idx % CLUSTER_COLORS.length];
          result.push({
            type: "scatter",
            mode: "markers",
            name: key,
            x: pts.map((p) => p.x),
            y: pts.map((p) => p.y),
            customdata: pts.map(makeCustomdata),
            hovertemplate: HOVER_TEMPLATE,
            marker: {
              color: pts.map((p) => hexToRgba(color, pointOpacity(p, 1, neighbourIds))),
              size: pts.map((p) => pointSize(p, neighbourIds)),
            },
            showlegend: false,
          });
        });
    } else if (colorMode === "assignee") {
      const counts = new Map<string, number>();
      for (const p of points) counts.set(p.assignee, (counts.get(p.assignee) ?? 0) + 1);
      const topAssignees = new Set(
        [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 12).map(([k]) => k)
      );
      const groups = new Map<string, ScatterPoint[]>();
      for (const p of points) {
        const key = topAssignees.has(p.assignee) ? p.assignee : "Other";
        if (!groups.has(key)) groups.set(key, []);
        groups.get(key)!.push(p);
      }
      const keys = [
        ...[...groups.keys()].filter((k) => k !== "Other").sort(),
        ...(groups.has("Other") ? ["Other"] : []),
      ];
      keys.forEach((key, idx) => {
        const pts = groups.get(key)!;
        const color = key === "Other" ? "#444455" : CLUSTER_COLORS[idx % CLUSTER_COLORS.length];
        result.push({
          type: "scatter",
          mode: "markers",
          name: key,
          x: pts.map((p) => p.x),
          y: pts.map((p) => p.y),
          customdata: pts.map(makeCustomdata),
          hovertemplate: HOVER_TEMPLATE,
          marker: {
            color: pts.map((p) => hexToRgba(color, pointOpacity(p, 1, neighbourIds))),
            size: pts.map((p) => pointSize(p, neighbourIds)),
          },
          showlegend: false,
        });
      });
    } else if (colorMode === "year") {
      const withYear = points.filter((p) => p.filing_year !== null);
      const noYear = points.filter((p) => p.filing_year === null);
      if (withYear.length) {
        result.push({
          type: "scatter",
          mode: "markers",
          x: withYear.map((p) => p.x),
          y: withYear.map((p) => p.y),
          customdata: withYear.map(makeCustomdata),
          hovertemplate: HOVER_TEMPLATE,
          marker: {
            color: withYear.map((p) => p.filing_year!),
            colorscale: [
              [0, "#06b6d4"],
              [0.5, "#a855f7"],
              [1, "#f43f5e"],
            ],
            showscale: true,
            colorbar: {
              thickness: 10,
              len: 0.5,
              bgcolor: "transparent",
              bordercolor: "transparent",
              tickfont: { color: "#8888a0", family: "IBM Plex Mono", size: 10 },
            },
            size: withYear.map((p) => pointSize(p, neighbourIds)),
            // Year mode: use opacity array since color is already a number (year)
            opacity: withYear.map((p) => {
              if (neighbourIds.has(p.id)) return 1;
              if (!hasActiveFilter) return 1;
              if (selectedClusters.length && !selectedClusters.includes(p.cluster_id)) return 0.05;
              if (selectedAssignees.length && !selectedAssignees.includes(p.assignee)) return 0.05;
              if (selectedCpcGroups.length && p.cpc_group && !selectedCpcGroups.includes(p.cpc_group))
                return 0.05;
              if (selectedCountries.length && !selectedCountries.includes(p.id.substring(0, 2)))
                return 0.05;
              if (yearRange && p.filing_year) {
                if (p.filing_year < yearRange[0] || p.filing_year > yearRange[1]) return 0.05;
              }
              return 1;
            }),
          },
          showlegend: false,
        });
      }
      if (noYear.length) {
        result.push({
          type: "scatter",
          mode: "markers",
          x: noYear.map((p) => p.x),
          y: noYear.map((p) => p.y),
          customdata: noYear.map(makeCustomdata),
          hovertemplate: HOVER_TEMPLATE,
          marker: { symbol: "x", size: 5, color: "#333340", opacity: 0.3 },
          showlegend: false,
        });
      }
    }

    return result;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    data,
    colorMode,
    selectedPatentId,
    hoveredPatentId,
    selectedClusters,
    selectedAssignees,
    selectedCpcGroups,
    selectedCountries,
    yearRange,
    hoveredAssignee,
  ]);

  // ── Neighbour lines (shapes) ────────────────────────────────────────────
  const shapes = useMemo(() => {
    if (!data) return [];
    const activeId = hoveredPatentId ?? selectedPatentId;
    if (!activeId) return [];
    const origin = data.points.find((p) => p.id === activeId);
    if (!origin) return [];
    const opacity = selectedPatentId && !hoveredPatentId ? 0.4 : 0.2;
    return (data.neighbours[activeId] ?? []).flatMap((nid) => {
      const n = data.points.find((p) => p.id === nid);
      if (!n) return [];
      return [
        {
          type: "line",
          x0: origin.x,
          y0: origin.y,
          x1: n.x,
          y1: n.y,
          xref: "x",
          yref: "y",
          line: { color: `rgba(255,255,255,${opacity})`, width: 1 },
        },
      ];
    });
  }, [data, hoveredPatentId, selectedPatentId]);

  // ── Visible point count (for empty-filter state) ────────────────────────
  const visibleCount = useMemo(() => {
    if (!data || !hasActiveFilter) return data?.points.length ?? 0;
    return data.points.filter((p) => {
      if (selectedClusters.length && !selectedClusters.includes(p.cluster_id)) return false;
      if (selectedAssignees.length && !selectedAssignees.includes(p.assignee)) return false;
      if (selectedCpcGroups.length && p.cpc_group && !selectedCpcGroups.includes(p.cpc_group))
        return false;
      if (selectedCountries.length && !selectedCountries.includes(p.id.substring(0, 2)))
        return false;
      if (yearRange && p.filing_year) {
        if (p.filing_year < yearRange[0] || p.filing_year > yearRange[1]) return false;
      }
      return true;
    }).length;
  }, [data, hasActiveFilter, selectedClusters, selectedAssignees, selectedCpcGroups, selectedCountries, yearRange]);

  // ── Layout ──────────────────────────────────────────────────────────────
  const layout = useMemo(
    () => ({
      paper_bgcolor: "transparent",
      plot_bgcolor: "transparent",
      xaxis: { visible: false, fixedrange: false },
      yaxis: { visible: false, fixedrange: false },
      showlegend: false,
      margin: { l: 0, r: 0, t: 0, b: 0 },
      dragmode: "lasso" as const,
      hovermode: "closest" as const,
      hoverlabel: {
        bgcolor: "#1a1a26",
        bordercolor: "#2a2a3a",
        font: { family: "IBM Plex Sans, sans-serif", size: 12, color: "#e4e4ed" },
      },
      font: { color: "#e4e4ed" },
      shapes,
      uirevision: "stable",
      transition: { duration: 300, easing: "cubic-in-out" },
    }),
    [shapes]
  );

  // ── Event handlers ──────────────────────────────────────────────────────
  const handleClick = useCallback(
    (event: any) => {
      const pt = event.points?.[0];
      if (!pt) return;
      const id = pt.customdata?.[0] as string;
      if (id) setSelectedPatent(id);
    },
    [setSelectedPatent]
  );

  const handleHover = useCallback(
    (event: any) => {
      const pt = event.points?.[0];
      if (!pt) return;
      const id = pt.customdata?.[0] as string;
      if (id) setHoveredPatent(id);
    },
    [setHoveredPatent]
  );

  const handleUnhover = useCallback(() => {
    setHoveredPatent(null);
  }, [setHoveredPatent]);

  const handleSelected = useCallback(
    (event: any) => {
      if (!event?.points?.length || !data) return;
      const ids = new Set(event.points.map((p: any) => p.customdata?.[0] as string));
      const clusterIds = [
        ...new Set(
          data.points
            .filter((p) => ids.has(p.id) && p.cluster_id !== -1)
            .map((p) => p.cluster_id)
        ),
      ] as number[];
      if (clusterIds.length) setSelectedClusters(clusterIds);
    },
    [data, setSelectedClusters]
  );

  // ── Legend items ────────────────────────────────────────────────────────
  const legendItems = useMemo(() => {
    if (!data) return [];
    if (colorMode === "cluster") {
      return Object.entries(data.clusters)
        .map(([id, info]) => ({
          key: Number(id),
          label: info.display_label,
          color: getClusterColor(Number(id)),
          count: data.points.filter((p) => p.cluster_id === Number(id)).length,
        }))
        .sort((a, b) => b.count - a.count);
    }
    if (colorMode === "cpc_group") {
      const counts = new Map<string, number>();
      for (const p of data.points) {
        const key = p.cpc_group ?? "Unknown";
        counts.set(key, (counts.get(key) ?? 0) + 1);
      }
      return [...counts.entries()]
        .sort((a, b) => b[1] - a[1])
        .map(([label, count], idx) => ({
          key: idx,
          label,
          color: CLUSTER_COLORS[idx % CLUSTER_COLORS.length],
          count,
        }));
    }
    if (colorMode === "assignee") {
      const counts = new Map<string, number>();
      for (const p of data.points) counts.set(p.assignee, (counts.get(p.assignee) ?? 0) + 1);
      return [...counts.entries()]
        .sort((a, b) => b[1] - a[1])
        .slice(0, 12)
        .map(([label, count], idx) => ({
          key: idx,
          label,
          color: CLUSTER_COLORS[idx % CLUSTER_COLORS.length],
          count,
        }));
    }
    return [];
  }, [data, colorMode]);

  const isLegendItemSelected = (item: { key: number; label: string }): boolean => {
    if (colorMode === "cluster") return selectedClusters.includes(item.key);
    if (colorMode === "assignee") return selectedAssignees.includes(item.label);
    if (colorMode === "cpc_group") return selectedCpcGroups.includes(item.label);
    return false;
  };

  const handleLegendClick = (item: { key: number; label: string }) => {
    if (colorMode === "cluster") toggleCluster(item.key);
    else if (colorMode === "assignee") toggleAssignee(item.label);
    else if (colorMode === "cpc_group") {
      setSelectedCpcGroups(
        selectedCpcGroups.includes(item.label)
          ? selectedCpcGroups.filter((g) => g !== item.label)
          : [...selectedCpcGroups, item.label]
      );
    }
  };

  // ── Render ───────────────────────────────────────────────────────────────
  if (!hasData) return null;

  if (isLoading) {
    return (
      <div style={centreStyle}>
        <Spinner />
        <span>Building semantic map…</span>
      </div>
    );
  }

  if (!data) {
    return (
      <div style={centreStyle}>
        {clusterCount === 0 && hasData ? (
          <span style={{ opacity: 0.5, maxWidth: 300, textAlign: "center", lineHeight: 1.6 }}>
            Semantic analysis requires at least 10 patents. Try a broader query or increase max
            results.
          </span>
        ) : (
          <span style={{ opacity: 0.4 }}>No scatter data</span>
        )}
      </div>
    );
  }

  return (
    <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column" }}>
      {/* ── Controls bar ── */}
      <div
        style={{
          flexShrink: 0,
          display: "flex",
          alignItems: "center",
          gap: "12px",
          padding: "0 12px",
          height: 36,
          borderBottom: "1px solid var(--border-subtle)",
          overflowX: "auto",
        }}
      >
        {/* Color mode radio group */}
        <div style={{ display: "flex", gap: "10px", flexShrink: 0 }}>
          {(["cluster", "cpc_group", "assignee", "year"] as const).map((mode, i) => (
            <label
              key={mode}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "4px",
                cursor: "pointer",
                color: colorMode === mode ? "var(--text-primary)" : "var(--text-muted)",
                fontSize: "0.6875rem",
                fontFamily: "var(--font-mono)",
                userSelect: "none",
                transition: "color 0.15s",
              }}
            >
              <input
                type="radio"
                name="colorMode"
                checked={colorMode === mode}
                onChange={() => setColorMode(mode)}
                style={{ accentColor: "var(--cluster-0)", cursor: "pointer" }}
              />
              {["Cluster", "CPC Group", "Assignee", "Year"][i]}
            </label>
          ))}
        </div>

        <div
          style={{ width: 1, height: 14, background: "var(--border-default)", flexShrink: 0 }}
        />

        {/* Legend chips */}
        <div style={{ display: "flex", gap: "5px", flexWrap: "wrap", alignItems: "center" }}>
          {legendItems.map((item) => {
            const selected = isLegendItemSelected(item);
            return (
              <button
                key={`${colorMode}-${item.key}`}
                onClick={() => handleLegendClick(item)}
                title={`${item.label} · ${item.count} patents`}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "4px",
                  background: selected ? "var(--bg-elevated)" : "none",
                  border: `1px solid ${selected ? item.color + "55" : "transparent"}`,
                  borderRadius: "var(--radius-sm)",
                  padding: "2px 6px 2px 4px",
                  cursor: "pointer",
                  color: selected ? "var(--text-primary)" : "var(--text-secondary)",
                  fontSize: "0.6875rem",
                  fontFamily: "var(--font-mono)",
                  transition: "all 0.15s",
                  whiteSpace: "nowrap",
                }}
              >
                <span
                  style={{
                    width: 8,
                    height: 8,
                    borderRadius: "50%",
                    background: item.color,
                    flexShrink: 0,
                  }}
                />
                <span
                  style={{
                    maxWidth: 110,
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                  }}
                >
                  {item.label}
                </span>
              </button>
            );
          })}
          {colorMode === "year" && (
            <span
              style={{
                fontSize: "0.6875rem",
                fontFamily: "var(--font-mono)",
                color: "var(--text-muted)",
              }}
            >
              Colour = filing year
            </span>
          )}
        </div>

        {/* Cross-domain shortcut */}
        <button
          onClick={() => setShowCrossDomain(true)}
          title="Show cross-domain patents"
          style={{
            marginLeft: "auto",
            flexShrink: 0,
            display: "flex",
            alignItems: "center",
            gap: 4,
            background: "none",
            border: "1px solid rgba(245,158,11,0.3)",
            borderRadius: "var(--radius-sm)",
            padding: "2px 7px",
            cursor: "pointer",
            color: "#f59e0b",
            fontSize: "0.625rem",
            fontFamily: "var(--font-mono)",
            letterSpacing: "0.04em",
          }}
        >
          ⇌ cross-domain
        </button>
      </div>

      {/* ── Plot ── */}
      <div style={{ flex: 1, minHeight: 0, position: "relative" }}>
        <Plot
          data={traces}
          layout={layout as any}
          config={{ displayModeBar: false, scrollZoom: true }}
          style={{ width: "100%", height: "100%" }}
          useResizeHandler
          onClick={handleClick}
          onHover={handleHover}
          onUnhover={handleUnhover}
          onSelected={handleSelected}
        />

        {/* Empty-filter overlay */}
        {hasActiveFilter && visibleCount === 0 && (
          <div
            style={{
              position: "absolute",
              inset: 0,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              pointerEvents: "none",
            }}
          >
            <div
              style={{
                background: "var(--bg-elevated)",
                border: "1px solid var(--border-default)",
                borderRadius: "var(--radius-md)",
                padding: "10px 18px",
                fontFamily: "var(--font-mono)",
                fontSize: "0.8125rem",
                color: "var(--text-muted)",
              }}
            >
              No patents match current filters
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Helpers ───────────────────────────────────────────────────────────────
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
        width: 20,
        height: 20,
        border: "2px solid var(--border-default)",
        borderTopColor: "var(--cluster-0)",
        borderRadius: "50%",
        animation: "spin 0.8s linear infinite",
      }}
    />
  );
}
