import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { X } from "lucide-react";
import { api } from "../api/client";
import { usePatentStore } from "../stores/usePatentStore";
import { groupColor, hexToRgba } from "../utils/colors";

// ─── Types ──────────────────────────────────────────────────────────────────

interface Mismatch {
  patent_id: string;
  title: string;
  assignee: string;
  patent_cpc: string;
  cluster_cpc: string;
  cluster_label: string;
}

// ─── Sub-components ─────────────────────────────────────────────────────────

function CPCChip({ label, color, prefix }: { label: string; color: string; prefix: string }) {
  return (
    <span
      style={{
        display: "inline-flex",
        flexDirection: "column",
        padding: "2px 7px",
        borderRadius: 4,
        background: hexToRgba(color, 0.12),
        border: `1px solid ${hexToRgba(color, 0.3)}`,
        flexShrink: 0,
      }}
    >
      <span
        style={{
          fontSize: "0.5rem",
          fontFamily: "var(--font-mono)",
          color: hexToRgba(color, 0.55),
          textTransform: "uppercase",
          letterSpacing: "0.06em",
          lineHeight: 1.4,
        }}
      >
        {prefix}
      </span>
      <span
        style={{
          fontSize: "0.6875rem",
          fontFamily: "var(--font-mono)",
          color,
          lineHeight: 1.3,
        }}
      >
        {label}
      </span>
    </span>
  );
}

function MismatchRow({
  mismatch,
  onClick,
}: {
  mismatch: Mismatch;
  onClick: () => void;
}) {
  const patentColor = groupColor(mismatch.patent_cpc);
  const clusterColor = groupColor(mismatch.cluster_label);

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
        padding: "10px 20px",
        cursor: "pointer",
      }}
      onMouseEnter={(e) =>
        ((e.currentTarget as HTMLElement).style.background = "var(--bg-hover)")
      }
      onMouseLeave={(e) =>
        ((e.currentTarget as HTMLElement).style.background = "transparent")
      }
    >
      {/* Title */}
      <div
        style={{
          fontSize: "0.8125rem",
          color: "var(--text-secondary)",
          overflow: "hidden",
          textOverflow: "ellipsis",
          whiteSpace: "nowrap",
          marginBottom: 3,
        }}
      >
        {mismatch.title}
      </div>

      {/* Assignee */}
      <div
        style={{
          fontSize: "0.6875rem",
          fontFamily: "var(--font-mono)",
          color: "var(--text-muted)",
          marginBottom: 7,
        }}
      >
        {mismatch.assignee}
      </div>

      {/* CPC mismatch arrow */}
      <div style={{ display: "flex", alignItems: "center", gap: 7, flexWrap: "wrap" }}>
        <CPCChip label={mismatch.patent_cpc} color={patentColor} prefix="patent CPC" />
        <span
          style={{
            color: "var(--text-muted)",
            fontSize: "0.75rem",
            fontFamily: "var(--font-mono)",
          }}
        >
          →
        </span>
        <CPCChip label={mismatch.cluster_label} color={clusterColor} prefix="semantic cluster" />
      </div>
    </button>
  );
}

// ─── Main drawer ─────────────────────────────────────────────────────────────

export function CrossDomainDrawer() {
  const hasData = usePatentStore((s) => s.hasData);
  const setShowCrossDomain = usePatentStore((s) => s.setShowCrossDomain);
  const setSelectedPatent = usePatentStore((s) => s.setSelectedPatent);

  const { data, isLoading } = useQuery({
    queryKey: ["crossdomain"],
    queryFn: api.crossdomain,
    enabled: hasData,
    retry: false,
    staleTime: Infinity,
  });

  const mismatches: Mismatch[] = data?.mismatches ?? [];
  const close = () => setShowCrossDomain(false);

  const handlePatentClick = (id: string) => {
    setShowCrossDomain(false);
    setSelectedPatent(id);
  };

  return (
    <>
      {/* Backdrop */}
      <motion.div
        key="cd-backdrop"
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
        key="cd-drawer"
        initial={{ x: "100%" }}
        animate={{ x: 0 }}
        exit={{ x: "100%" }}
        transition={{ type: "spring", damping: 32, stiffness: 320, mass: 0.8 }}
        style={{
          position: "fixed",
          top: 0,
          right: 0,
          width: 480,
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
        {/* Header */}
        <div
          style={{
            flexShrink: 0,
            padding: "16px 20px 14px",
            borderBottom: "1px solid var(--border-default)",
            display: "flex",
            alignItems: "flex-start",
            gap: 12,
          }}
        >
          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 8, marginBottom: 6 }}>
              <h2
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "0.9375rem",
                  fontWeight: 700,
                  color: "var(--text-primary)",
                }}
              >
                Cross-Domain Patents
              </h2>
              {!isLoading && (
                <span
                  style={{
                    fontFamily: "var(--font-mono)",
                    fontSize: "0.75rem",
                    color: "#f59e0b",
                  }}
                >
                  {mismatches.length}
                </span>
              )}
            </div>
            <p
              style={{
                fontSize: "0.75rem",
                color: "var(--text-muted)",
                lineHeight: 1.55,
              }}
            >
              Patents where semantic similarity disagrees with CPC classification. These may
              represent cross-domain innovation or emerging technology areas.
            </p>
          </div>

          <button
            onClick={close}
            aria-label="Close"
            style={{
              background: "none",
              border: "none",
              color: "var(--text-muted)",
              cursor: "pointer",
              padding: 4,
              borderRadius: "var(--radius-sm)",
              display: "flex",
              alignItems: "center",
              flexShrink: 0,
            }}
          >
            <X size={16} />
          </button>
        </div>

        {/* Content */}
        {isLoading ? (
          <div style={centreStyle}>
            <Spinner />
            <span>Loading…</span>
          </div>
        ) : mismatches.length === 0 ? (
          <div style={centreStyle}>
            <span style={{ opacity: 0.4 }}>No cross-domain patents found</span>
          </div>
        ) : (
          <div style={{ flex: 1, overflowY: "auto" }}>
            {mismatches.map((m) => (
              <MismatchRow
                key={m.patent_id}
                mismatch={m}
                onClick={() => handlePatentClick(m.patent_id)}
              />
            ))}
          </div>
        )}
      </motion.div>
    </>
  );
}

// ─── Shared UI ───────────────────────────────────────────────────────────────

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
        borderTopColor: "#f59e0b",
        borderRadius: "50%",
        animation: "spin 0.8s linear infinite",
      }}
    />
  );
}
