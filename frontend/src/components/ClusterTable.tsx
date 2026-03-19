import { useQuery } from "@tanstack/react-query";
import { useMemo } from "react";
import { api } from "../api/client";
import type { ClusterSummary } from "../api/client";
import { usePatentStore } from "../stores/usePatentStore";
import { getClusterColor, hexToRgba } from "../utils/colors";

// ─── Helpers ───────────────────────────────────────────────────────────────

function yearOf(dateStr: string | null): string {
  if (!dateStr) return "—";
  return dateStr.slice(0, 4);
}

function dateRange(earliest: string | null, latest: string | null): string {
  const e = yearOf(earliest);
  const l = yearOf(latest);
  if (e === "—" && l === "—") return "—";
  if (e === l) return e;
  return `${e}–${l}`;
}

// ─── Row ───────────────────────────────────────────────────────────────────

function ClusterRow({
  cluster,
  index,
  isSelected,
  hasCrossDomain,
  onClick,
  onCrossDomainClick,
}: {
  cluster: ClusterSummary;
  index: number;
  isSelected: boolean;
  hasCrossDomain: boolean;
  onClick: () => void;
  onCrossDomainClick: (e: React.MouseEvent) => void;
}) {
  const color = getClusterColor(cluster.id);
  const isNoise = cluster.id === -1;

  const bg = isSelected
    ? hexToRgba(color, 0.12)
    : index % 2 === 0
    ? "var(--bg-secondary)"
    : "var(--bg-surface)";

  return (
    <tr
      onClick={onClick}
      style={{
        background: bg,
        cursor: "pointer",
        transition: "background 0.1s",
      }}
      onMouseEnter={(e) => {
        if (!isSelected) (e.currentTarget as HTMLElement).style.background = "var(--bg-hover)";
      }}
      onMouseLeave={(e) => {
        (e.currentTarget as HTMLElement).style.background = bg;
      }}
    >
      {/* Colour dot */}
      <td style={{ ...TD, width: 20, paddingLeft: 10 }}>
        <span
          style={{
            display: "inline-block",
            width: 8,
            height: 8,
            borderRadius: "50%",
            background: isNoise ? "#333340" : color,
            flexShrink: 0,
          }}
        />
      </td>

      {/* Label */}
      <td style={{ ...TD, maxWidth: 0 }}>
        <div
          style={{
            overflow: "hidden",
            textOverflow: "ellipsis",
            whiteSpace: "nowrap",
            color: isSelected ? "var(--text-primary)" : "var(--text-secondary)",
            fontSize: "0.75rem",
          }}
          title={
            cluster.keywords.length
              ? `${cluster.label}\n${cluster.keywords.join(", ")}`
              : cluster.label
          }
        >
          {cluster.label}
        </div>
        {hasCrossDomain && (
          <button
            onClick={onCrossDomainClick}
            title="Cross-domain patents: semantic cluster disagrees with CPC classification"
            style={{
              display: "inline-block",
              marginTop: 2,
              padding: "0 4px",
              fontSize: "0.5625rem",
              fontFamily: "var(--font-mono)",
              color: "#f59e0b",
              background: "rgba(245,158,11,0.12)",
              border: "1px solid rgba(245,158,11,0.3)",
              borderRadius: 3,
              cursor: "pointer",
              lineHeight: "14px",
              letterSpacing: "0.02em",
            }}
          >
            ⇌ cross-domain
          </button>
        )}
      </td>

      {/* Count */}
      <td
        style={{
          ...TD,
          width: 44,
          textAlign: "right",
          fontFamily: "var(--font-mono)",
          fontSize: "0.75rem",
          color: "var(--text-secondary)",
          paddingRight: 10,
        }}
      >
        {cluster.patent_count}
      </td>

      {/* Top assignees */}
      <td
        style={{
          ...TD,
          width: 130,
          fontSize: "0.6875rem",
          color: "var(--text-muted)",
          overflow: "hidden",
          maxWidth: 0,
        }}
      >
        <div
          style={{
            overflow: "hidden",
            textOverflow: "ellipsis",
            whiteSpace: "nowrap",
          }}
          title={cluster.top_assignees.join(", ")}
        >
          {cluster.top_assignees.slice(0, 2).join(", ") || "—"}
        </div>
      </td>

      {/* Date range */}
      <td
        style={{
          ...TD,
          width: 76,
          fontFamily: "var(--font-mono)",
          fontSize: "0.6875rem",
          color: "var(--text-muted)",
          paddingRight: 10,
          whiteSpace: "nowrap",
        }}
      >
        {dateRange(cluster.earliest, cluster.latest)}
      </td>
    </tr>
  );
}

// Common TD style
const TD: React.CSSProperties = {
  padding: "5px 4px",
  borderBottom: "1px solid var(--border-subtle)",
  verticalAlign: "middle",
};

const TH: React.CSSProperties = {
  padding: "5px 4px",
  fontSize: "0.625rem",
  fontFamily: "var(--font-mono)",
  color: "var(--text-muted)",
  textTransform: "uppercase",
  letterSpacing: "0.06em",
  textAlign: "left",
  fontWeight: 500,
  borderBottom: "1px solid var(--border-default)",
  background: "var(--bg-secondary)",
  position: "sticky",
  top: 0,
  zIndex: 1,
  userSelect: "none",
  whiteSpace: "nowrap",
};

// ─── Main component ────────────────────────────────────────────────────────

export function ClusterTable() {
  const hasData = usePatentStore((s) => s.hasData);
  const selectedClusters = usePatentStore((s) => s.selectedClusters);
  const toggleCluster = usePatentStore((s) => s.toggleCluster);
  const setShowCrossDomain = usePatentStore((s) => s.setShowCrossDomain);
  const selectedCountries = usePatentStore((s) => s.selectedCountries);

  const { data: clusterData, isLoading } = useQuery({
    queryKey: ["clusters"],
    queryFn: api.clusters,
    enabled: hasData,
    retry: false,
    staleTime: Infinity,
  });

  // Reuse cached scatter data to find cross-domain clusters
  const { data: scatterData } = useQuery({
    queryKey: ["scatter"],
    queryFn: api.scatter,
    enabled: hasData,
    retry: false,
    staleTime: Infinity,
  });

  const crossDomainClusterIds = useMemo(() => {
    if (!scatterData) return new Set<number>();
    return new Set(
      scatterData.points
        .filter((p) => p.is_cross_domain)
        .map((p) => p.cluster_id)
    );
  }, [scatterData]);

  const clusterIdsInCountries = useMemo(() => {
    if (!selectedCountries.length || !scatterData) return null;
    return new Set(
      scatterData.points
        .filter((p) => selectedCountries.includes(p.id.substring(0, 2)))
        .map((p) => p.cluster_id)
    );
  }, [scatterData, selectedCountries]);

  if (!hasData) return null;

  if (isLoading) {
    return <ClusterSkeleton />;
  }

  if (!clusterData?.clusters.length) {
    return (
      <div style={centreStyle}>
        <span style={{ opacity: 0.4 }}>No cluster data</span>
      </div>
    );
  }

  const visibleClusters = clusterIdsInCountries
    ? (clusterData?.clusters ?? []).filter((c) => clusterIdsInCountries.has(c.id))
    : (clusterData?.clusters ?? []);

  // Sort by patent count descending, noise last
  const sorted = [...visibleClusters].sort((a, b) => {
    if (a.id === -1) return 1;
    if (b.id === -1) return -1;
    return b.patent_count - a.patent_count;
  });

  const handleCrossDomainClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    setShowCrossDomain(true);
  };

  return (
    <div style={{ width: "100%", height: "100%", overflow: "auto" }}>
      {/* Header row */}
      <div
        style={{
          padding: "4px 10px 4px",
          fontSize: "0.6875rem",
          fontFamily: "var(--font-mono)",
          color: "var(--text-muted)",
          textTransform: "uppercase",
          letterSpacing: "0.06em",
          background: "var(--bg-secondary)",
          borderBottom: "1px solid var(--border-subtle)",
          display: "flex",
          alignItems: "center",
          gap: "8px",
          position: "sticky",
          top: 0,
          zIndex: 2,
        }}
      >
        <span>Clusters · {visibleClusters.length}</span>
        {clusterData.noise_count > 0 && (
          <span style={{ color: "var(--text-muted)", opacity: 0.6 }}>
            · {clusterData.noise_count} unclustered
          </span>
        )}
        {selectedClusters.length > 0 && (
          <button
            onClick={() =>
              usePatentStore.getState().setSelectedClusters([])
            }
            style={{
              marginLeft: "auto",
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

      {/* Table */}
      <table
        style={{
          width: "100%",
          borderCollapse: "collapse",
          tableLayout: "fixed",
        }}
      >
        <thead>
          <tr>
            <th style={{ ...TH, width: 20, paddingLeft: 10 }} />
            <th style={{ ...TH }}>Label</th>
            <th style={{ ...TH, width: 44, textAlign: "right", paddingRight: 10 }}>#</th>
            <th style={{ ...TH, width: 130 }}>Top Assignees</th>
            <th style={{ ...TH, width: 76, paddingRight: 10 }}>Range</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((cluster, idx) => (
            <ClusterRow
              key={cluster.id}
              cluster={cluster}
              index={idx}
              isSelected={selectedClusters.includes(cluster.id)}
              hasCrossDomain={crossDomainClusterIds.has(cluster.id)}
              onClick={() => toggleCluster(cluster.id)}
              onCrossDomainClick={handleCrossDomainClick}
            />
          ))}
        </tbody>
      </table>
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

function ClusterSkeleton() {
  return (
    <div>
      <div
        style={{
          padding: "4px 10px",
          borderBottom: "1px solid var(--border-subtle)",
          background: "var(--bg-secondary)",
        }}
      >
        <div className="skeleton" style={{ width: 80, height: 11 }} />
      </div>
      {Array.from({ length: 6 }).map((_, i) => (
        <div
          key={i}
          style={{
            display: "flex",
            alignItems: "center",
            gap: 8,
            padding: "7px 10px",
            borderBottom: "1px solid var(--border-subtle)",
            background: i % 2 === 0 ? "var(--bg-secondary)" : "var(--bg-surface)",
          }}
        >
          <div className="skeleton" style={{ width: 8, height: 8, borderRadius: "50%", flexShrink: 0 }} />
          <div className="skeleton" style={{ flex: 1, height: 12, maxWidth: `${40 + (i * 13) % 30}%` }} />
          <div className="skeleton" style={{ width: 22, height: 12, marginLeft: "auto" }} />
        </div>
      ))}
    </div>
  );
}
