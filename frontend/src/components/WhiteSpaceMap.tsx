import { useQuery } from "@tanstack/react-query";
import { useMemo, useState, useCallback } from "react";
import { api } from "../api/client";
import type { WhitespaceNode } from "../api/client";
import { usePatentStore } from "../stores/usePatentStore";

// ─── Constants ─────────────────────────────────────────────────────────────

const DENSITY_COLOR: Record<string, string> = {
  crowded: "#ef4444",
  moderate: "#f59e0b",
  sparse: "#22c55e",
  unknown: "#55556a",
};

const DENSITY_ORDER: Record<string, number> = {
  sparse: 0,
  moderate: 1,
  crowded: 2,
  unknown: 3,
};

function densityColor(d: string): string {
  return DENSITY_COLOR[d] ?? DENSITY_COLOR.unknown;
}

/** Continuous green → orange → red based on count / maxCount (0–1). */
function countColor(t: number): string {
  // 0 = sparse green, 0.5 = moderate orange, 1 = crowded red
  const clamped = Math.max(0, Math.min(1, t));
  if (clamped < 0.5) {
    // green → orange
    const p = clamped * 2;
    const r = Math.round(34 + (245 - 34) * p);
    const g = Math.round(197 + (158 - 197) * p);
    const b = Math.round(94 + (11 - 94) * p);
    return `rgb(${r},${g},${b})`;
  }
  // orange → red
  const p = (clamped - 0.5) * 2;
  const r = Math.round(245 + (239 - 245) * p);
  const g = Math.round(158 + (68 - 158) * p);
  const b = Math.round(11 + (68 - 11) * p);
  return `rgb(${r},${g},${b})`;
}

// Muted section colors for group headers
const SECTION_COLORS: Record<string, string> = {
  A: "#6366f1",
  B: "#ec4899",
  C: "#f59e0b",
  D: "#22c55e",
  E: "#14b8a6",
  F: "#3b82f6",
  G: "#a855f7",
  H: "#ef4444",
};

function sectionColor(s: string): string {
  return SECTION_COLORS[s] ?? "#55556a";
}

// ─── Cell component ────────────────────────────────────────────────────────

function DensityCell({
  node,
  maxCount,
  isSelected,
  onClick,
  onMouseEnter,
  onMouseMove,
  onMouseLeave,
}: {
  node: WhitespaceNode;
  maxCount: number;
  isSelected: boolean;
  onClick: () => void;
  onMouseEnter: (e: React.MouseEvent) => void;
  onMouseMove: (e: React.MouseEvent) => void;
  onMouseLeave: () => void;
}) {
  const [hovered, setHovered] = useState(false);
  const t = maxCount > 1 ? Math.log(node.count + 1) / Math.log(maxCount + 1) : 0;
  const color = countColor(t);

  return (
    <button
      onClick={onClick}
      onMouseEnter={(e) => { setHovered(true); onMouseEnter(e); }}
      onMouseMove={onMouseMove}
      onMouseLeave={() => { setHovered(false); onMouseLeave(); }}
      style={{
        background: color + (hovered ? "44" : "22"),
        border: `1.5px solid ${isSelected ? "#ffffff" : color + (hovered ? "90" : "60")}`,
        borderRadius: "var(--radius-sm)",
        color: color,
        fontSize: "0.625rem",
        fontFamily: "var(--font-mono)",
        padding: "4px 6px",
        cursor: "pointer",
        transition: "all 0.1s",
        display: "flex",
        flexDirection: "column",
        alignItems: "flex-start",
        gap: 1,
        minWidth: 0,
      }}
    >
      <span style={{
        overflow: "hidden",
        textOverflow: "ellipsis",
        whiteSpace: "nowrap",
        width: "100%",
        textAlign: "left",
      }}>
        {node.id}
      </span>
      <span style={{
        fontSize: "0.5625rem",
        color: "var(--text-muted)",
        opacity: 0.7,
      }}>
        {node.count}
      </span>
    </button>
  );
}

// ─── Main component ────────────────────────────────────────────────────────

export function WhiteSpaceMap() {
  const hasData = usePatentStore((s) => s.hasData);
  const selectedClusters = usePatentStore((s) => s.selectedClusters);
  const selectedAssignees = usePatentStore((s) => s.selectedAssignees);
  const selectedCpcGroups = usePatentStore((s) => s.selectedCpcGroups);
  const setSelectedCpcGroups = usePatentStore((s) => s.setSelectedCpcGroups);
  const selectedCountries = usePatentStore((s) => s.selectedCountries);

  const filters = useMemo(() => ({
    clusters: selectedClusters,
    assignees: selectedAssignees,
    cpcGroups: selectedCpcGroups,
    countries: selectedCountries,
  }), [selectedClusters, selectedAssignees, selectedCpcGroups, selectedCountries]);

  const [tooltip, setTooltip] = useState<{
    x: number;
    y: number;
    node: WhitespaceNode;
  } | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["whitespace", "subclass", filters],
    queryFn: () => api.whitespace("subclass", filters),
    enabled: hasData,
    retry: false,
    staleTime: Infinity,
  });

  // ── Group by section, sort sparse-first within each ───────────────────
  const maxCount = useMemo(
    () => Math.max(...(data?.nodes.map((n) => n.count) ?? [1])),
    [data]
  );

  const sections = useMemo(() => {
    if (!data?.nodes.length) return [];

    const bySection = new Map<string, WhitespaceNode[]>();
    for (const n of data.nodes) {
      const sec = n.section || n.id[0];
      if (!bySection.has(sec)) bySection.set(sec, []);
      bySection.get(sec)!.push(n);
    }

    return [...bySection.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([sec, nodes]) => ({
        section: sec,
        nodes: nodes.sort(
          (a, b) => (DENSITY_ORDER[a.density] ?? 3) - (DENSITY_ORDER[b.density] ?? 3)
        ),
      }));
  }, [data]);

  // ── Handlers ─────────────────────────────────────────────────────────
  const handleClick = useCallback(
    (id: string) => {
      const current = selectedCpcGroups;
      setSelectedCpcGroups(
        current.includes(id) ? current.filter((g) => g !== id) : [...current, id]
      );
    },
    [selectedCpcGroups, setSelectedCpcGroups]
  );

  const handleClearSelection = useCallback(() => {
    setSelectedCpcGroups([]);
  }, [setSelectedCpcGroups]);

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
          Technology Space
        </span>

        {/* Density legend */}
        <div style={{ display: "flex", gap: "10px", marginLeft: "auto" }}>
          {(["sparse", "moderate", "crowded"] as const).map((d) => (
            <span
              key={d}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 4,
                fontSize: "0.5625rem",
                fontFamily: "var(--font-mono)",
                color: "var(--text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.04em",
              }}
            >
              <span
                style={{
                  width: 7,
                  height: 7,
                  borderRadius: "50%",
                  background: DENSITY_COLOR[d],
                  flexShrink: 0,
                }}
              />
              {d}
            </span>
          ))}
        </div>

        {selectedCpcGroups.length > 0 && (
          <button
            onClick={handleClearSelection}
            style={{
              background: "none",
              border: "none",
              color: "var(--text-muted)",
              fontSize: "0.6875rem",
              fontFamily: "var(--font-mono)",
              cursor: "pointer",
              padding: "1px 4px",
            }}
          >
            clear
          </button>
        )}
      </div>

      {/* Grid area */}
      <div style={{ flex: 1, overflow: "auto", padding: "8px 10px" }}>
        {isLoading ? (
          <div style={centreStyle}>
            <Spinner />
            <span>Loading technology map…</span>
          </div>
        ) : !data?.nodes.length ? (
          <div style={centreStyle}>
            <span style={{ opacity: 0.4 }}>No whitespace data</span>
          </div>
        ) : (
          sections.map(({ section, nodes }) => (
            <div key={section} style={{ marginBottom: 10 }}>
              {/* Section header */}
              <div
                style={{
                  fontSize: "0.625rem",
                  fontFamily: "var(--font-mono)",
                  color: sectionColor(section),
                  textTransform: "uppercase",
                  letterSpacing: "0.06em",
                  padding: "2px 0 4px",
                  borderBottom: `1px solid ${sectionColor(section)}25`,
                  marginBottom: 4,
                  display: "flex",
                  alignItems: "center",
                  gap: 6,
                }}
              >
                <span>{section}</span>
                <span style={{ color: "var(--text-muted)", opacity: 0.5 }}>
                  {nodes.length}
                </span>
              </div>

              {/* Cells grid */}
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fill, minmax(64px, 1fr))",
                  gap: 3,
                }}
              >
                {nodes.map((node) => (
                  <DensityCell
                    key={node.id}
                    node={node}
                    maxCount={maxCount}
                    isSelected={selectedCpcGroups.includes(node.id)}
                    onClick={() => handleClick(node.id)}
                    onMouseEnter={(e) =>
                      setTooltip({ x: e.clientX, y: e.clientY, node })
                    }
                    onMouseMove={(e) =>
                      setTooltip((prev) =>
                        prev ? { ...prev, x: e.clientX, y: e.clientY } : null
                      )
                    }
                    onMouseLeave={() => setTooltip(null)}
                  />
                ))}
              </div>
            </div>
          ))
        )}
      </div>

      {/* Tooltip */}
      {tooltip && (
        <div
          ref={(el) => {
            if (!el) return;
            const rect = el.getBoundingClientRect();
            const vw = window.innerWidth;
            const vh = window.innerHeight;
            let x = tooltip.x + 12;
            let y = tooltip.y - 10;
            if (x + rect.width > vw - 8) x = tooltip.x - rect.width - 12;
            if (y + rect.height > vh - 8) y = vh - rect.height - 8;
            if (x < 8) x = 8;
            if (y < 8) y = 8;
            el.style.left = `${x}px`;
            el.style.top = `${y}px`;
          }}
          style={{
            position: "fixed",
            left: -9999,
            top: -9999,
            background: "#1a1a26",
            border: "1px solid #2a2a3a",
            borderRadius: "var(--radius-md)",
            padding: "8px 10px",
            pointerEvents: "none",
            zIndex: 100,
            minWidth: 140,
          }}
        >
          <div
            style={{
              fontFamily: "var(--font-mono)",
              fontSize: "0.8125rem",
              fontWeight: 600,
              color: densityColor(tooltip.node.density),
              marginBottom: 4,
            }}
          >
            {tooltip.node.id}
          </div>
          <div
            style={{
              fontSize: "0.75rem",
              color: "var(--text-secondary)",
              display: "flex",
              flexDirection: "column",
              gap: 2,
            }}
          >
            <span>
              <span style={{ color: "var(--text-muted)", fontFamily: "var(--font-mono)", fontSize: "0.6875rem" }}>
                patents{" "}
              </span>
              <span style={{ fontFamily: "var(--font-mono)" }}>{tooltip.node.count}</span>
            </span>
            <span>
              <span style={{ color: "var(--text-muted)", fontFamily: "var(--font-mono)", fontSize: "0.6875rem" }}>
                density{" "}
              </span>
              <span
                style={{
                  fontFamily: "var(--font-mono)",
                  color: densityColor(tooltip.node.density),
                }}
              >
                {tooltip.node.density}
              </span>
            </span>
            <span>
              <span style={{ color: "var(--text-muted)", fontFamily: "var(--font-mono)", fontSize: "0.6875rem" }}>
                section{" "}
              </span>
              <span style={{ fontFamily: "var(--font-mono)" }}>{tooltip.node.section}</span>
            </span>
          </div>
        </div>
      )}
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
