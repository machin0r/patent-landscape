import { AnimatePresence, motion } from "framer-motion";
import { useQuery } from "@tanstack/react-query";
import { useMemo } from "react";
import { usePatentStore } from "../stores/usePatentStore";
import { api } from "../api/client";
import { getClusterColor, groupColor, hexToRgba } from "../utils/colors";

// ─── Animated pill ──────────────────────────────────────────────────────────

function Pill({
  label,
  color,
  onRemove,
}: {
  label: string;
  color: string;
  onRemove: () => void;
}) {
  return (
    <motion.span
      layout
      initial={{ opacity: 0, scale: 0.85 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.85 }}
      transition={{ duration: 0.15 }}
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "5px",
        padding: "2px 6px 2px 9px",
        borderRadius: "999px",
        fontSize: "0.6875rem",
        fontFamily: "var(--font-mono)",
        background: hexToRgba(color, 0.14),
        border: `1px solid ${hexToRgba(color, 0.35)}`,
        color: color,
        whiteSpace: "nowrap",
      }}
    >
      {label}
      <button
        onClick={onRemove}
        style={{
          background: "none",
          border: "none",
          color: hexToRgba(color, 0.6),
          cursor: "pointer",
          padding: 0,
          fontSize: "0.875rem",
          lineHeight: 1,
          display: "flex",
          alignItems: "center",
        }}
      >
        ×
      </button>
    </motion.span>
  );
}

// ─── Main component ─────────────────────────────────────────────────────────

export function FilterBar() {
  const hasData = usePatentStore((s) => s.hasData);
  const selectedClusters = usePatentStore((s) => s.selectedClusters);
  const selectedAssignees = usePatentStore((s) => s.selectedAssignees);
  const selectedCpcGroups = usePatentStore((s) => s.selectedCpcGroups);
  const yearRange = usePatentStore((s) => s.yearRange);
  const toggleCluster = usePatentStore((s) => s.toggleCluster);
  const toggleAssignee = usePatentStore((s) => s.toggleAssignee);
  const setSelectedCpcGroups = usePatentStore((s) => s.setSelectedCpcGroups);
  const selectedCountries = usePatentStore((s) => s.selectedCountries);
  const toggleCountry = usePatentStore((s) => s.toggleCountry);
  const setYearRange = usePatentStore((s) => s.setYearRange);
  const clearFilters = usePatentStore((s) => s.clearFilters);

  // Reuse cached cluster data to show display labels instead of raw IDs
  const { data: clusterData } = useQuery({
    queryKey: ["clusters"],
    queryFn: api.clusters,
    enabled: hasData,
    retry: false,
    staleTime: Infinity,
  });

  const { data: scatterData } = useQuery({
    queryKey: ["scatter"],
    queryFn: api.scatter,
    enabled: hasData,
    staleTime: Infinity,
  });
  const availableCountries = useMemo(
    () => [...new Set(scatterData?.points.map((p) => p.id.substring(0, 2)) ?? [])].sort(),
    [scatterData]
  );

  const clusterLabelMap = new Map<number, string>(
    clusterData?.clusters.map((c) => [c.id, c.label]) ?? []
  );

  const hasFilters =
    selectedClusters.length > 0 ||
    selectedAssignees.length > 0 ||
    selectedCpcGroups.length > 0 ||
    selectedCountries.length > 0 ||
    yearRange !== null;

  if (!hasData) return null;

  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: "6px",
        padding: "4px 16px",
        borderTop: "1px solid var(--border-subtle)",
        flexWrap: "wrap",
      }}
    >
      {availableCountries.length > 0 && (
        <div style={{ display: "flex", gap: "4px", alignItems: "center", flexShrink: 0 }}>
          <span style={{ fontSize: "0.625rem", fontFamily: "var(--font-mono)", color: "var(--text-muted)", marginRight: 2 }}>
            Country
          </span>
          {availableCountries.map((code) => {
            const active = selectedCountries.includes(code);
            return (
              <button
                key={code}
                onClick={() => toggleCountry(code)}
                style={{
                  background: active ? hexToRgba("#94a3b8", 0.18) : "none",
                  border: `1px solid ${active ? "#94a3b8" : "rgba(148,163,184,0.25)"}`,
                  borderRadius: "var(--radius-sm)",
                  color: active ? "#94a3b8" : "var(--text-muted)",
                  fontSize: "0.625rem",
                  fontFamily: "var(--font-mono)",
                  padding: "1px 5px",
                  cursor: "pointer",
                  transition: "all 0.12s",
                }}
              >
                {code}
              </button>
            );
          })}
        </div>
      )}

      <AnimatePresence mode="popLayout">
        {selectedClusters.map((id) => (
          <Pill
            key={`c-${id}`}
            label={clusterLabelMap.get(id) ?? `Cluster ${id}`}
            color={getClusterColor(id)}
            onRemove={() => toggleCluster(id)}
          />
        ))}

        {selectedAssignees.map((name) => (
          <Pill
            key={`a-${name}`}
            label={name}
            color={groupColor(name)}
            onRemove={() => toggleAssignee(name)}
          />
        ))}

        {selectedCpcGroups.map((g) => (
          <Pill
            key={`g-${g}`}
            label={g}
            color={groupColor(g)}
            onRemove={() => setSelectedCpcGroups(selectedCpcGroups.filter((x) => x !== g))}
          />
        ))}

        {yearRange && (
          <Pill
            key="year"
            label={`${yearRange[0]}–${yearRange[1]}`}
            color="#6366f1"
            onRemove={() => setYearRange(null)}
          />
        )}
      </AnimatePresence>

      {hasFilters && (
        <button
          onClick={clearFilters}
          style={{
            marginLeft: "auto",
            background: "none",
            border: "none",
            color: "var(--text-muted)",
            fontSize: "0.6875rem",
            fontFamily: "var(--font-mono)",
            cursor: "pointer",
            padding: "2px 4px",
          }}
        >
          Clear all
        </button>
      )}
    </div>
  );
}
