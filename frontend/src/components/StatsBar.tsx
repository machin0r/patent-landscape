import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { usePatentStore } from "../stores/usePatentStore";

export function StatsBar() {
  const patentCount = usePatentStore((s) => s.patentCount);
  const clusterCount = usePatentStore((s) => s.clusterCount);
  const setShowCrossDomain = usePatentStore((s) => s.setShowCrossDomain);

  const { data: assigneesData } = useQuery({
    queryKey: ["assignees"],
    queryFn: api.assignees,
    staleTime: Infinity,
  });

  const { data: scatterData } = useQuery({
    queryKey: ["scatter"],
    queryFn: api.scatter,
    staleTime: Infinity,
  });

  const { data: crossDomainData } = useQuery({
    queryKey: ["crossdomain"],
    queryFn: api.crossdomain,
    staleTime: Infinity,
  });

  const dominantAssignee = assigneesData?.assignees?.[0]?.assignee ?? null;

  const dateRange = (() => {
    if (!scatterData?.points?.length) return null;
    const years = scatterData.points
      .map((p) => p.filing_year)
      .filter((y): y is number => y !== null);
    if (!years.length) return null;
    const min = Math.min(...years);
    const max = Math.max(...years);
    return min === max ? String(min) : `${min}–${max}`;
  })();

  const crossDomainCount = crossDomainData?.mismatches?.length ?? null;

  return (
    <div
      style={{
        flexShrink: 0,
        height: 32,
        display: "flex",
        alignItems: "center",
        padding: "0 16px",
        gap: 0,
        borderBottom: "1px solid var(--border-subtle)",
        background: "var(--bg-secondary)",
        fontSize: "0.6875rem",
        fontFamily: "var(--font-mono)",
        color: "var(--text-muted)",
        whiteSpace: "nowrap",
        overflow: "hidden",
      }}
    >
      {patentCount !== null && patentCount !== undefined && (
        <span>{patentCount} patents</span>
      )}
      {dateRange && <span style={{ marginLeft: 6 }}>· {dateRange}</span>}
      {clusterCount !== null && clusterCount !== undefined && clusterCount > 0 && (
        <span style={{ marginLeft: 6 }}>· {clusterCount} clusters</span>
      )}
      {dominantAssignee && (
        <span style={{ marginLeft: 6 }}>· {dominantAssignee} dominant</span>
      )}
      {crossDomainCount !== null && (
        <>
          <span style={{ marginLeft: 6 }}>· </span>
          <button
            onClick={() => setShowCrossDomain(true)}
            style={{
              background: "none",
              border: "none",
              padding: 0,
              cursor: "pointer",
              color: "#f59e0b",
              fontSize: "0.6875rem",
              fontFamily: "var(--font-mono)",
              marginLeft: 4,
            }}
          >
            {crossDomainCount} cross-domain
          </button>
        </>
      )}
    </div>
  );
}
