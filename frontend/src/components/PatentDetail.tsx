import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { ExternalLink, X } from "lucide-react";
import { api } from "../api/client";
import { usePatentStore } from "../stores/usePatentStore";
import { getClusterColor, groupColor, hexToRgba } from "../utils/colors";

// ─── Types ─────────────────────────────────────────────────────────────────

interface PatentRecord {
  patent_id: string;
  title: string;
  filing_date: string | null;
  publication_date: string | null;
  assignees: string[];
  inventors: string[];
  cpc_codes: string[];
  abstract: string;
  citation_count: number | null;
}

// ─── Sub-components ────────────────────────────────────────────────────────

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div style={{ marginBottom: 16 }}>
      <div
        style={{
          fontSize: "0.6rem",
          fontFamily: "var(--font-mono)",
          color: "var(--text-muted)",
          textTransform: "uppercase",
          letterSpacing: "0.08em",
          marginBottom: 6,
        }}
      >
        {title}
      </div>
      {children}
    </div>
  );
}

function Chip({
  label,
  color,
  onClick,
}: {
  label: string;
  color: string;
  onClick?: () => void;
}) {
  return (
    <button
      onClick={onClick}
      style={{
        display: "inline-flex",
        alignItems: "center",
        padding: "2px 7px",
        borderRadius: 4,
        fontSize: "0.6875rem",
        fontFamily: "var(--font-mono)",
        background: hexToRgba(color, 0.15),
        color: color,
        border: `1px solid ${hexToRgba(color, 0.35)}`,
        cursor: onClick ? "pointer" : "default",
        transition: "background 0.12s",
        whiteSpace: "nowrap",
        maxWidth: 160,
        overflow: "hidden",
        textOverflow: "ellipsis",
      }}
      title={label}
    >
      {label}
    </button>
  );
}

function SimilarPatentRow({
  point,
  onClick,
}: {
  point: { id: string; title: string; cluster_label: string; cluster_id: number };
  onClick: () => void;
}) {
  const color = getClusterColor(point.cluster_id);
  return (
    <button
      onClick={onClick}
      style={{
        display: "block",
        width: "100%",
        textAlign: "left",
        background: "none",
        border: "none",
        borderBottom: "1px solid var(--border-subtle)",
        padding: "7px 0",
        cursor: "pointer",
      }}
      onMouseEnter={(e) =>
        ((e.currentTarget as HTMLElement).style.background = "var(--bg-hover)")
      }
      onMouseLeave={(e) =>
        ((e.currentTarget as HTMLElement).style.background = "transparent")
      }
    >
      <div
        style={{
          fontSize: "0.75rem",
          color: "var(--text-secondary)",
          overflow: "hidden",
          textOverflow: "ellipsis",
          whiteSpace: "nowrap",
          marginBottom: 2,
        }}
      >
        {point.title}
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
        <span
          style={{
            width: 6,
            height: 6,
            borderRadius: "50%",
            background: color,
            flexShrink: 0,
          }}
        />
        <span
          style={{
            fontSize: "0.625rem",
            fontFamily: "var(--font-mono)",
            color: "var(--text-muted)",
          }}
        >
          {point.cluster_label}
        </span>
      </div>
    </button>
  );
}

// ─── Main drawer ───────────────────────────────────────────────────────────

export function PatentDetail() {
  const selectedPatentId = usePatentStore((s) => s.selectedPatentId);
  const setSelectedPatent = usePatentStore((s) => s.setSelectedPatent);
  const toggleAssignee = usePatentStore((s) => s.toggleAssignee);
  const setSelectedCpcGroups = usePatentStore((s) => s.setSelectedCpcGroups);
  const selectedCpcGroups = usePatentStore((s) => s.selectedCpcGroups);

  const { data: patent, isLoading } = useQuery<PatentRecord>({
    queryKey: ["patent", selectedPatentId],
    queryFn: () => api.patent(selectedPatentId!),
    enabled: !!selectedPatentId,
    retry: false,
    staleTime: Infinity,
  });

  // Pull cluster info and neighbours from the cached scatter data
  const { data: scatterData } = useQuery({
    queryKey: ["scatter"],
    queryFn: api.scatter,
    enabled: !!selectedPatentId,
    retry: false,
    staleTime: Infinity,
  });

  const scatterPoint = scatterData?.points.find((p) => p.id === selectedPatentId);
  const clusterId = scatterPoint?.cluster_id ?? -1;
  const clusterInfo = clusterId !== -1 ? scatterData?.clusters[clusterId] : null;
  const clusterColor = getClusterColor(clusterId);

  const neighbourIds = selectedPatentId
    ? (scatterData?.neighbours[selectedPatentId] ?? [])
    : [];
  const neighbourPoints = neighbourIds
    .map((id) => scatterData?.points.find((p) => p.id === id))
    .filter((p): p is NonNullable<typeof p> => !!p);

  const espacenetUrl = selectedPatentId
    ? `https://worldwide.espacenet.com/patent/search?q=pn%3D${encodeURIComponent(selectedPatentId)}`
    : "#";

  const close = () => setSelectedPatent(null);

  return (
    <>
      {/* Backdrop — dims content behind drawer, closes on click */}
      <motion.div
        key="backdrop"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.2 }}
        onClick={close}
        style={{
          position: "fixed",
          inset: 0,
          background: "rgba(0,0,0,0.18)",
          zIndex: 40,
        }}
      />

      {/* Drawer */}
      <motion.div
        key="drawer"
        initial={{ x: "100%" }}
        animate={{ x: 0 }}
        exit={{ x: "100%" }}
        transition={{ type: "spring", damping: 32, stiffness: 320, mass: 0.8 }}
        style={{
          position: "fixed",
          top: 0,
          right: 0,
          width: 420,
          height: "100vh",
          background: "var(--bg-secondary)",
          borderLeft: "1px solid var(--border-default)",
          boxShadow: "-8px 0 32px rgba(0,0,0,0.4)",
          zIndex: 50,
          display: "flex",
          flexDirection: "column",
          overflow: "hidden",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* ── Close button ── */}
        <button
          onClick={close}
          aria-label="Close"
          style={{
            position: "absolute",
            top: 12,
            right: 12,
            background: "none",
            border: "none",
            color: "var(--text-muted)",
            cursor: "pointer",
            padding: 4,
            borderRadius: "var(--radius-sm)",
            display: "flex",
            alignItems: "center",
            zIndex: 1,
          }}
        >
          <X size={16} />
        </button>

        {/* ── Content ── */}
        {isLoading || !patent ? (
          <div style={centreStyle}>
            <Spinner />
            <span>{isLoading ? "Loading patent…" : "No data"}</span>
          </div>
        ) : (
          <div
            style={{
              flex: 1,
              overflowY: "auto",
              padding: "20px 20px 32px",
            }}
          >
            {/* Title */}
            <h2
              style={{
                fontFamily: "var(--font-mono)",
                fontSize: "0.9375rem",
                fontWeight: 700,
                color: "var(--text-primary)",
                lineHeight: 1.4,
                marginBottom: 10,
                paddingRight: 24, // avoid overlap with X button
              }}
            >
              {patent.title}
            </h2>

            {/* Patent ID + Espacenet link */}
            <div style={{ marginBottom: 16, display: "flex", alignItems: "center", gap: 8 }}>
              <span
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "0.75rem",
                  color: "var(--text-muted)",
                }}
              >
                {patent.patent_id}
              </span>
              <a
                href={espacenetUrl}
                target="_blank"
                rel="noopener noreferrer"
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 3,
                  fontSize: "0.6875rem",
                  fontFamily: "var(--font-mono)",
                  color: "var(--text-accent)",
                  textDecoration: "none",
                }}
              >
                Espacenet <ExternalLink size={10} />
              </a>
            </div>

            {/* Dates */}
            <Section title="Dates">
              <div
                style={{
                  display: "flex",
                  gap: 20,
                  fontSize: "0.75rem",
                  fontFamily: "var(--font-mono)",
                  color: "var(--text-secondary)",
                }}
              >
                {patent.filing_date && (
                  <span>
                    <span style={{ color: "var(--text-muted)", fontSize: "0.6875rem" }}>
                      Filed{" "}
                    </span>
                    {patent.filing_date}
                  </span>
                )}
                {patent.publication_date && (
                  <span>
                    <span style={{ color: "var(--text-muted)", fontSize: "0.6875rem" }}>
                      Published{" "}
                    </span>
                    {patent.publication_date}
                  </span>
                )}
              </div>
            </Section>

            {/* Assignees */}
            {patent.assignees.length > 0 && (
              <Section title="Assignees">
                <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
                  {patent.assignees.map((a) => (
                    <Chip
                      key={a}
                      label={a}
                      color={groupColor(a)}
                      onClick={() => {
                        toggleAssignee(a);
                        close();
                      }}
                    />
                  ))}
                </div>
              </Section>
            )}

            {/* CPC codes */}
            {patent.cpc_codes.length > 0 && (
              <Section title="CPC Codes">
                <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
                  {patent.cpc_codes.map((code) => (
                    <Chip
                      key={code}
                      label={code}
                      color={groupColor(code)}
                      onClick={() => {
                        // Extract the group prefix (e.g. "B22F3/00" → "B22F")
                        const group = code.split("/")[0];
                        setSelectedCpcGroups(
                          selectedCpcGroups.includes(group)
                            ? selectedCpcGroups.filter((g) => g !== group)
                            : [...selectedCpcGroups, group]
                        );
                      }}
                    />
                  ))}
                </div>
              </Section>
            )}

            {/* Abstract */}
            {patent.abstract && (
              <Section title="Abstract">
                <p
                  style={{
                    fontSize: "0.8125rem",
                    color: "var(--text-secondary)",
                    lineHeight: 1.65,
                  }}
                >
                  {patent.abstract}
                </p>
              </Section>
            )}

            {/* Cluster */}
            {clusterInfo && (
              <Section title="Semantic Cluster">
                <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
                  <span
                    style={{
                      width: 10,
                      height: 10,
                      borderRadius: "50%",
                      background: clusterColor,
                      flexShrink: 0,
                    }}
                  />
                  <span
                    style={{
                      fontFamily: "var(--font-mono)",
                      fontSize: "0.8125rem",
                      color: "var(--text-primary)",
                      fontWeight: 600,
                    }}
                  >
                    {clusterInfo.display_label}
                  </span>
                </div>
                {clusterInfo.keywords.length > 0 && (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                    {clusterInfo.keywords.map((kw) => (
                      <span
                        key={kw}
                        style={{
                          fontSize: "0.625rem",
                          fontFamily: "var(--font-mono)",
                          padding: "1px 5px",
                          borderRadius: 3,
                          background: hexToRgba(clusterColor, 0.12),
                          color: hexToRgba(clusterColor, 0.9),
                          border: `1px solid ${hexToRgba(clusterColor, 0.25)}`,
                        }}
                      >
                        {kw}
                      </span>
                    ))}
                  </div>
                )}
              </Section>
            )}

            {/* Similar patents */}
            {neighbourPoints.length > 0 && (
              <Section title="Similar Patents">
                <div>
                  {neighbourPoints.map((p) => (
                    <SimilarPatentRow
                      key={p.id}
                      point={p}
                      onClick={() => setSelectedPatent(p.id)}
                    />
                  ))}
                </div>
              </Section>
            )}

            {/* Inventors (if any) */}
            {patent.inventors.length > 0 && (
              <Section title="Inventors">
                <p
                  style={{
                    fontSize: "0.75rem",
                    color: "var(--text-muted)",
                    fontFamily: "var(--font-mono)",
                    lineHeight: 1.6,
                  }}
                >
                  {patent.inventors.join(" · ")}
                </p>
              </Section>
            )}
          </div>
        )}
      </motion.div>
    </>
  );
}

// ─── Shared UI ─────────────────────────────────────────────────────────────

const centreStyle: React.CSSProperties = {
  flex: 1,
  display: "flex",
  flexDirection: "column",
  alignItems: "center",
  justifyContent: "center",
  gap: 10,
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
