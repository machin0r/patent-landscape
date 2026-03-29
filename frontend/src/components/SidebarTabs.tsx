import { useState } from "react";
import { AssigneePanel } from "./AssigneePanel";
import { ClusterTable } from "./ClusterTable";
import { Timeline } from "./Timeline";
import { WhiteSpaceMap } from "./WhiteSpaceMap";

type Tab = "assignees" | "clusters" | "timeline" | "whitespace";

const TABS: { id: Tab; label: string; icon: string }[] = [
  { id: "assignees", label: "Assignees", icon: "A" },
  { id: "clusters", label: "Clusters", icon: "C" },
  { id: "timeline", label: "Timeline", icon: "T" },
  { id: "whitespace", label: "Whitespace", icon: "W" },
];

interface SidebarTabsProps {
  isNarrow: boolean;
}

export function SidebarTabs({ isNarrow }: SidebarTabsProps) {
  const [active, setActive] = useState<Tab>("assignees");

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%", overflow: "hidden" }}>
      {/* Tab bar */}
      <div
        style={{
          flexShrink: 0,
          display: "flex",
          borderBottom: "1px solid var(--border-subtle)",
          height: 32,
        }}
      >
        {TABS.map((tab) => {
          const isActive = active === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActive(tab.id)}
              style={{
                flex: 1,
                background: "none",
                border: "none",
                borderBottom: isActive ? "2px solid var(--cluster-0)" : "2px solid transparent",
                cursor: "pointer",
                color: isActive ? "var(--text-primary)" : "var(--text-muted)",
                fontSize: "0.6875rem",
                fontFamily: "var(--font-mono)",
                padding: "0 4px",
                transition: "color 0.15s, border-color 0.15s",
                whiteSpace: "nowrap",
                overflow: "hidden",
                textOverflow: "ellipsis",
              }}
            >
              {isNarrow ? tab.icon : tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab content */}
      <div style={{ flex: 1, overflow: "auto", minHeight: 0 }}>
        {active === "assignees" && <AssigneePanel />}
        {active === "clusters" && <ClusterTable />}
        {active === "timeline" && <Timeline />}
        {active === "whitespace" && <WhiteSpaceMap />}
      </div>
    </div>
  );
}
