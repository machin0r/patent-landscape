import { useQuery } from "@tanstack/react-query";
import Plot from "../utils/Plot";
import { useMemo, useState } from "react";
import { api } from "../api/client";
import { usePatentStore } from "../stores/usePatentStore";
import { groupColor } from "../utils/colors";

// ─── Sparkline (dots per year, inline SVG) ─────────────────────────────────

function Sparkline({ data }: { data: Record<number, number> }) {
  const years = Object.keys(data).map(Number).sort();
  if (years.length < 2) return null;

  const W = 72, H = 18, PAD = 2;
  const minY = years[0], maxY = years[years.length - 1];
  const maxC = Math.max(...Object.values(data));

  const xOf = (yr: number) => PAD + ((yr - minY) / (maxY - minY)) * (W - PAD * 2);
  const yOf = (c: number) => H - PAD - (c / maxC) * (H - PAD * 2);

  return (
    <svg width={W} height={H} style={{ display: "block", flexShrink: 0 }}>
      <polyline
        points={years.map((yr) => `${xOf(yr)},${yOf(data[yr] ?? 0)}`).join(" ")}
        fill="none"
        stroke="var(--text-muted)"
        strokeWidth={1}
        opacity={0.4}
      />
      {years.map((yr) => (
        <circle
          key={yr}
          cx={xOf(yr)}
          cy={yOf(data[yr] ?? 0)}
          r={2}
          fill="var(--text-muted)"
          opacity={0.7}
        />
      ))}
    </svg>
  );
}

// ─── Shared mini-plot layout ────────────────────────────────────────────────

const MINI_LAYOUT_BASE = {
  paper_bgcolor: "transparent",
  plot_bgcolor: "transparent",
  font: { color: "#8888a0", family: "IBM Plex Mono, monospace", size: 10 },
  showlegend: false,
};

// ─── Detail view ────────────────────────────────────────────────────────────

interface AssigneeDetailData {
  name: string;
  patent_count: number;
  patents: { id: string; title: string; filing_date: string }[];
  cpc_spread: Record<string, number>;
  timeline: Record<string, number>;
  clusters: Record<string, number>;
}

function AssigneeDetail({
  data,
  onClose,
  onSelectPatent,
}: {
  data: AssigneeDetailData;
  onClose: () => void;
  onSelectPatent: (id: string) => void;
}) {
  const color = groupColor(data.name);

  const timelineYears = Object.keys(data.timeline).map(Number).sort();
  const timelineCounts = timelineYears.map((y) => data.timeline[String(y)]);

  const cpcEntries = Object.entries(data.cpc_spread)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 8);

  const sectionStyle: React.CSSProperties = {
    padding: "6px 12px 2px",
    fontSize: "0.6875rem",
    fontFamily: "var(--font-mono)",
    color: "var(--text-muted)",
    textTransform: "uppercase",
    letterSpacing: "0.06em",
  };

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        height: "100%",
        overflow: "auto",
      }}
    >
      {/* Header */}
      <div
        style={{
          padding: "10px 12px 8px",
          borderBottom: "1px solid var(--border-subtle)",
          borderLeft: `3px solid ${color}`,
          flexShrink: 0,
        }}
      >
        <div style={{ display: "flex", alignItems: "flex-start", gap: "8px" }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div
              style={{
                fontSize: "0.875rem",
                fontWeight: 700,
                color: "var(--text-primary)",
                overflow: "hidden",
                textOverflow: "ellipsis",
                whiteSpace: "nowrap",
              }}
            >
              {data.name}
            </div>
            <div
              style={{
                fontSize: "0.75rem",
                fontFamily: "var(--font-mono)",
                color: "var(--text-muted)",
                marginTop: 2,
              }}
            >
              {data.patent_count} patents
            </div>
          </div>
          <button
            onClick={onClose}
            title="Deselect"
            style={{
              background: "none",
              border: "none",
              color: "var(--text-muted)",
              cursor: "pointer",
              fontSize: "1.1rem",
              lineHeight: 1,
              padding: "0 2px",
              flexShrink: 0,
            }}
          >
            ×
          </button>
        </div>
      </div>

      {/* Filing timeline */}
      {timelineYears.length > 0 && (
        <>
          <div style={sectionStyle}>Filing Timeline</div>
          <div style={{ height: 80, flexShrink: 0 }}>
            <Plot
              data={[
                {
                  type: "bar",
                  x: timelineYears,
                  y: timelineCounts,
                  marker: { color, opacity: 0.8 },
                },
              ]}
              layout={
                {
                  ...MINI_LAYOUT_BASE,
                  height: 80,
                  margin: { l: 28, r: 8, t: 4, b: 22 },
                  xaxis: {
                    gridcolor: "transparent",
                    tickfont: { size: 9, color: "#55556a", family: "IBM Plex Mono" },
                  },
                  yaxis: {
                    gridcolor: "#1e1e2e",
                    tickfont: { size: 9, color: "#55556a", family: "IBM Plex Mono" },
                  },
                } as any
              }
              config={{ displayModeBar: false }}
              style={{ width: "100%", height: "80px" }}
              useResizeHandler
            />
          </div>
        </>
      )}

      {/* CPC spread */}
      {cpcEntries.length > 0 && (
        <>
          <div style={sectionStyle}>CPC Groups</div>
          <div style={{ height: Math.min(cpcEntries.length * 18 + 24, 140), flexShrink: 0 }}>
            <Plot
              data={[
                {
                  type: "bar",
                  orientation: "h",
                  y: cpcEntries.map(([g]) => g),
                  x: cpcEntries.map(([, c]) => c),
                  marker: { color, opacity: 0.8 },
                },
              ]}
              layout={
                {
                  ...MINI_LAYOUT_BASE,
                  height: Math.min(cpcEntries.length * 18 + 24, 140),
                  margin: { l: 52, r: 8, t: 4, b: 16 },
                  xaxis: {
                    gridcolor: "#1e1e2e",
                    tickfont: { size: 9, color: "#55556a", family: "IBM Plex Mono" },
                  },
                  yaxis: {
                    autorange: "reversed",
                    gridcolor: "transparent",
                    tickfont: { size: 9, color: "#8888a0", family: "IBM Plex Mono" },
                  },
                } as any
              }
              config={{ displayModeBar: false }}
              style={{ width: "100%", height: `${Math.min(cpcEntries.length * 18 + 24, 140)}px` }}
              useResizeHandler
            />
          </div>
        </>
      )}

      {/* Patent list */}
      <div style={sectionStyle}>Patents</div>
      <div style={{ flex: 1, overflow: "auto" }}>
        {data.patents.map((p) => (
          <PatentRow key={p.id} patent={p} onClick={() => onSelectPatent(p.id)} />
        ))}
      </div>
    </div>
  );
}

function PatentRow({
  patent,
  onClick,
}: {
  patent: { id: string; title: string; filing_date: string };
  onClick: () => void;
}) {
  const [hovered, setHovered] = useState(false);
  return (
    <div
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        padding: "5px 12px",
        cursor: "pointer",
        background: hovered ? "var(--bg-hover)" : "transparent",
        borderBottom: "1px solid var(--border-subtle)",
        transition: "background 0.1s",
      }}
    >
      <div
        style={{
          fontSize: "0.75rem",
          color: "var(--text-secondary)",
          overflow: "hidden",
          textOverflow: "ellipsis",
          whiteSpace: "nowrap",
        }}
      >
        {patent.title}
      </div>
      {patent.filing_date && patent.filing_date !== "None" && (
        <div
          style={{
            fontSize: "0.6875rem",
            fontFamily: "var(--font-mono)",
            color: "var(--text-muted)",
            marginTop: 1,
          }}
        >
          {patent.filing_date}
        </div>
      )}
    </div>
  );
}

// ─── Assignee card ─────────────────────────────────────────────────────────

function AssigneeCard({
  assignee,
  patentCount,
  primaryGroup,
  sparkline,
  isSelected,
  isHovered,
  onMouseEnter,
  onMouseLeave,
  onClick,
}: {
  assignee: string;
  patentCount: number;
  primaryGroup: string;
  sparkline: Record<number, number>;
  isSelected: boolean;
  isHovered: boolean;
  onMouseEnter: () => void;
  onMouseLeave: () => void;
  onClick: () => void;
}) {
  const color = groupColor(assignee);
  const bg = isSelected
    ? "var(--bg-elevated)"
    : isHovered
    ? "var(--bg-hover)"
    : "transparent";

  return (
    <div
      onClick={onClick}
      onMouseEnter={onMouseEnter}
      onMouseLeave={onMouseLeave}
      style={{
        padding: "7px 12px",
        cursor: "pointer",
        background: bg,
        borderLeft: isSelected ? `3px solid ${color}` : "3px solid transparent",
        transition: "background 0.1s",
      }}
    >
      {/* Row 1: name + count */}
      <div style={{ display: "flex", alignItems: "baseline", gap: "8px", marginBottom: 4 }}>
        <span
          style={{
            flex: 1,
            fontWeight: 600,
            fontSize: "0.8125rem",
            color: isSelected ? "var(--text-primary)" : "var(--text-secondary)",
            overflow: "hidden",
            textOverflow: "ellipsis",
            whiteSpace: "nowrap",
          }}
        >
          {assignee}
        </span>
        <span
          style={{
            flexShrink: 0,
            fontFamily: "var(--font-mono)",
            fontSize: "0.75rem",
            color: "var(--text-secondary)",
          }}
        >
          {patentCount}
        </span>
      </div>

      {/* Row 2: CPC chip + sparkline */}
      <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
        {primaryGroup && (
          <span
            style={{
              fontSize: "0.625rem",
              fontFamily: "var(--font-mono)",
              padding: "1px 5px",
              borderRadius: 3,
              background: groupColor(primaryGroup) + "20",
              color: groupColor(primaryGroup),
              border: `1px solid ${groupColor(primaryGroup)}40`,
              flexShrink: 0,
              maxWidth: 80,
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
            }}
          >
            {primaryGroup}
          </span>
        )}
        <div style={{ flex: 1 }} />
        <Sparkline data={sparkline} />
      </div>
    </div>
  );
}

// ─── Main component ────────────────────────────────────────────────────────

export function AssigneePanel() {
  const hasData = usePatentStore((s) => s.hasData);
  const selectedAssignees = usePatentStore((s) => s.selectedAssignees);
  const toggleAssignee = usePatentStore((s) => s.toggleAssignee);
  const hoveredAssignee = usePatentStore((s) => s.hoveredAssignee);
  const setHoveredAssignee = usePatentStore((s) => s.setHoveredAssignee);
  const setSelectedPatent = usePatentStore((s) => s.setSelectedPatent);
  const selectedCountries = usePatentStore((s) => s.selectedCountries);

  const { data: assigneeData, isLoading } = useQuery({
    queryKey: ["assignees"],
    queryFn: api.assignees,
    enabled: hasData,
    retry: false,
    staleTime: Infinity,
  });

  // Reuse the cached scatter data to build sparklines — no extra requests
  const { data: scatterData } = useQuery({
    queryKey: ["scatter"],
    queryFn: api.scatter,
    enabled: hasData,
    retry: false,
    staleTime: Infinity,
  });

  // Per-assignee per-year patent counts, computed from scatter points
  const sparklines = useMemo(() => {
    const result: Record<string, Record<number, number>> = {};
    if (!scatterData) return result;
    for (const p of scatterData.points) {
      if (!p.filing_year) continue;
      if (!result[p.assignee]) result[p.assignee] = {};
      result[p.assignee][p.filing_year] = (result[p.assignee][p.filing_year] ?? 0) + 1;
    }
    return result;
  }, [scatterData]);

  const filteredAssigneeNames = useMemo(() => {
    if (!selectedCountries.length || !scatterData) return null;
    return new Set(
      scatterData.points
        .filter((p) => selectedCountries.includes(p.id.substring(0, 2)))
        .map((p) => p.assignee)
    );
  }, [scatterData, selectedCountries]);

  // Fetch full detail when exactly one assignee is selected
  const detailName = selectedAssignees.length === 1 ? selectedAssignees[0] : null;
  const { data: detailData, isLoading: detailLoading } = useQuery({
    queryKey: ["assignee", detailName],
    queryFn: () => api.assigneeDetail(detailName!),
    enabled: !!detailName,
    retry: false,
    staleTime: Infinity,
  });

  if (!hasData) return null;

  if (isLoading) {
    return <AssigneeSkeleton />;
  }

  if (!assigneeData?.assignees.length) {
    return (
      <div style={centreStyle}>
        <span style={{ opacity: 0.4 }}>No assignee data</span>
      </div>
    );
  }

  // ── Detail view (exactly one selected) ─────────────────────────────────
  if (detailName) {
    if (detailLoading || !detailData) {
      return (
        <div style={centreStyle}>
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
          <span>Loading {detailName}…</span>
        </div>
      );
    }
    return (
      <AssigneeDetail
        data={detailData}
        onClose={() => toggleAssignee(detailName)}
        onSelectPatent={setSelectedPatent}
      />
    );
  }

  // ── List view ───────────────────────────────────────────────────────────
  const visibleAssignees = filteredAssigneeNames
    ? (assigneeData?.assignees ?? []).filter((a) => filteredAssigneeNames.has(a.assignee))
    : (assigneeData?.assignees ?? []);

  return (
    <div style={{ paddingTop: 4 }}>
      <div
        style={{
          padding: "4px 12px 6px",
          fontSize: "0.6875rem",
          fontFamily: "var(--font-mono)",
          color: "var(--text-muted)",
          textTransform: "uppercase",
          letterSpacing: "0.06em",
        }}
      >
        Assignees · {visibleAssignees.length}
      </div>

      {visibleAssignees.map((a) => (
        <AssigneeCard
          key={a.assignee}
          assignee={a.assignee}
          patentCount={a.patent_count}
          primaryGroup={a.primary_group}
          sparkline={sparklines[a.assignee] ?? {}}
          isSelected={selectedAssignees.includes(a.assignee)}
          isHovered={hoveredAssignee === a.assignee}
          onMouseEnter={() => setHoveredAssignee(a.assignee)}
          onMouseLeave={() => setHoveredAssignee(null)}
          onClick={() => toggleAssignee(a.assignee)}
        />
      ))}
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

function AssigneeSkeleton() {
  return (
    <div style={{ padding: "8px 0" }}>
      {Array.from({ length: 7 }).map((_, i) => (
        <div key={i} style={{ padding: "7px 12px", borderBottom: "1px solid var(--border-subtle)" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
            <div className="skeleton" style={{ flex: 1, height: 13, maxWidth: `${55 + (i * 17) % 35}%` }} />
            <div className="skeleton" style={{ width: 24, height: 13, flexShrink: 0 }} />
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div className="skeleton" style={{ width: 36, height: 10 }} />
            <div style={{ flex: 1 }} />
            <div className="skeleton" style={{ width: 72, height: 10 }} />
          </div>
        </div>
      ))}
    </div>
  );
}
