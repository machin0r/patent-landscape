import { AnimatePresence, motion } from "framer-motion";
import { useQuery } from "@tanstack/react-query";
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

  const clusterLabelMap = new Map<number, string>(
    clusterData?.clusters.map((c) => [c.id, c.label]) ?? []
  );

  const hasFilters =
    selectedClusters.length > 0 ||
    selectedAssignees.length > 0 ||
    selectedCpcGroups.length > 0 ||
    yearRange !== null;

  if (!hasFilters) return null;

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
    </div>
  );
}
