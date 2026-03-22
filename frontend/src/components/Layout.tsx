import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { SearchPanel } from "./SearchPanel";
import { FilterBar } from "./FilterBar";
import { ScatterPlot } from "./ScatterPlot";
import { AssigneePanel } from "./AssigneePanel";
import { ClusterTable } from "./ClusterTable";
import { Timeline } from "./Timeline";
import { WhiteSpaceMap } from "./WhiteSpaceMap";
import { PatentDetail } from "./PatentDetail";
import { CrossDomainDrawer } from "./CrossDomain";
import { usePatentStore } from "../stores/usePatentStore";

// ─── Responsive hook ────────────────────────────────────────────────────────

function useWindowWidth() {
  const [width, setWidth] = useState(window.innerWidth);
  useEffect(() => {
    const handler = () => setWidth(window.innerWidth);
    window.addEventListener("resize", handler);
    return () => window.removeEventListener("resize", handler);
  }, []);
  return width;
}

// ─── Search loading screen ──────────────────────────────────────────────────

const LOADING_PHASES = [
  "Fetching patents from EPO API…",
  "Running semantic analysis…",
  "Building landscape…",
];

function SearchLoadingScreen() {
  const [phase, setPhase] = useState(0);

  useEffect(() => {
    const t1 = setTimeout(() => setPhase(1), 3500);
    const t2 = setTimeout(() => setPhase(2), 9000);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
    };
  }, []);

  return (
    <div
      style={{
        flex: 1,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        gap: 32,
        background: "var(--bg-primary)",
      }}
    >
      {/* Pulsing rings */}
      <div style={{ position: "relative", width: 72, height: 72 }}>
        {[0, 10, 20].map((inset, i) => (
          <div
            key={i}
            style={{
              position: "absolute",
              inset,
              borderRadius: "50%",
              border: "1.5px solid var(--cluster-0)",
              animation: `pulse-ring 2.2s ease-in-out infinite ${i * 0.45}s`,
              opacity: 1 - i * 0.3,
            }}
          />
        ))}
      </div>

      {/* Phase messages */}
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-start",
          gap: 10,
        }}
      >
        {LOADING_PHASES.map((msg, i) => (
          <div
            key={i}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              fontSize: "0.8125rem",
              fontFamily: "var(--font-mono)",
              color:
                i < phase
                  ? "var(--text-muted)"
                  : i === phase
                  ? "var(--text-secondary)"
                  : "#2a2a3a",
              transition: "color 0.5s",
            }}
          >
            <span
              style={{
                width: 14,
                textAlign: "center",
                color:
                  i < phase
                    ? "var(--density-sparse)"
                    : i === phase
                    ? "var(--cluster-0)"
                    : "#2a2a3a",
                transition: "color 0.5s",
              }}
            >
              {i < phase ? "✓" : i === phase ? "·" : "·"}
            </span>
            {msg}
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Empty state ────────────────────────────────────────────────────────────

function EmptyState() {
  return (
    <div
      style={{
        flex: 1,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        color: "var(--text-muted)",
      }}
    >
      <div style={{ textAlign: "center" }}>
        <h2
          style={{
            fontSize: "1.5rem",
            marginBottom: "0.5rem",
            fontFamily: "var(--font-mono)",
            color: "var(--text-secondary)",
            letterSpacing: "-0.02em",
          }}
        >
          Patent Landscape Visualiser
        </h2>
        <p style={{ fontSize: "0.875rem" }}>
          Enter a technology keyword above to map the patent landscape
        </p>
        <p
          style={{
            marginTop: 16,
            fontSize: "0.6875rem",
            fontFamily: "var(--font-mono)",
            color: "var(--text-muted)",
            opacity: 0.6,
          }}
        >
          Press / to focus search · 1–4 to switch colour mode
        </p>
      </div>
    </div>
  );
}

// ─── Main layout ────────────────────────────────────────────────────────────

export function Layout() {
  const isLoading = usePatentStore((s) => s.isLoading);
  const hasData = usePatentStore((s) => s.hasData);
  const selectedPatentId = usePatentStore((s) => s.selectedPatentId);
  const setSelectedPatent = usePatentStore((s) => s.setSelectedPatent);
  const showCrossDomain = usePatentStore((s) => s.showCrossDomain);
  const setShowCrossDomain = usePatentStore((s) => s.setShowCrossDomain);
  const setColorMode = usePatentStore((s) => s.setColorMode);

  const windowWidth = useWindowWidth();
  const isNarrow = windowWidth < 1200;
  const isVeryNarrow = windowWidth < 900;

  // Keyboard shortcuts
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement).tagName;
      const isInput = tag === "INPUT" || tag === "TEXTAREA";

      if (e.key === "Escape") {
        if (selectedPatentId) {
          setSelectedPatent(null);
        } else if (showCrossDomain) {
          setShowCrossDomain(false);
        }
      }

      if (e.key === "/" && !isInput) {
        e.preventDefault();
        document.querySelector<HTMLInputElement>("input[type=text]")?.focus();
      }

      // 1–4: switch colour mode
      if (!isInput && ["1", "2", "3", "4"].includes(e.key)) {
        const modes = ["cluster", "cpc_group", "assignee", "year"] as const;
        setColorMode(modes[parseInt(e.key) - 1]);
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [selectedPatentId, showCrossDomain, setSelectedPatent, setShowCrossDomain, setColorMode]);

  return (
    <div
      style={{
        height: "100vh",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        background: "var(--bg-primary)",
      }}
    >
      {/* ── Top bar ── */}
      <header
        style={{
          flexShrink: 0,
          borderBottom: "1px solid var(--border-subtle)",
          background: "var(--bg-secondary)",
        }}
      >
        <SearchPanel />
        <AnimatePresence>
          {hasData && (
            <motion.div
              key="filterbar"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.2 }}
              style={{ overflow: "hidden" }}
            >
              <FilterBar />
            </motion.div>
          )}
        </AnimatePresence>
      </header>

      {/* ── Main canvas ── */}
      {isLoading && !hasData ? (
        <SearchLoadingScreen />
      ) : hasData ? (
        <div
          style={{
            flex: 1,
            display: "flex",
            flexDirection: isNarrow ? "column" : "row",
            overflow: isNarrow ? "auto" : "hidden",
          }}
        >
          {/* Left / top: scatter + bottom row */}
          <div
            style={{
              flex: isNarrow ? "none" : "3 1 0",
              height: isNarrow ? "65vh" : undefined,
              minHeight: isNarrow ? 480 : undefined,
              display: "flex",
              flexDirection: "column",
              overflow: "hidden",
              minWidth: isNarrow ? undefined : 500,
            }}
          >
            {/* Scatter — hero */}
            <div style={{ flex: 1, overflow: "hidden", minHeight: 0 }}>
              <ScatterPlot />
            </div>

            {/* Bottom row: timeline + whitespace */}
            <div
              style={{
                height: isVeryNarrow ? 200 : 280,
                flexShrink: 0,
                display: "flex",
                borderTop: "1px solid var(--border-subtle)",
              }}
            >
              <div style={{ flex: 1, overflow: "hidden" }}>
                <Timeline />
              </div>
              {!isVeryNarrow && (
                <div
                  style={{
                    flex: 1,
                    overflow: "hidden",
                    borderLeft: "1px solid var(--border-subtle)",
                  }}
                >
                  <WhiteSpaceMap />
                </div>
              )}
            </div>
          </div>

          {/* Right / bottom: assignee panel + cluster table */}
          <div
            style={{
              flex: isNarrow ? "none" : "2 1 0",
              height: isNarrow ? "40vh" : undefined,
              minHeight: isNarrow ? 320 : undefined,
              display: "flex",
              flexDirection: isNarrow ? "row" : "column",
              overflow: "hidden",
              borderLeft: isNarrow ? "none" : "1px solid var(--border-subtle)",
              borderTop: isNarrow ? "1px solid var(--border-subtle)" : "none",
            }}
          >
            <div style={{ flex: 1, overflow: "auto" }}>
              <AssigneePanel />
            </div>
            <div
              style={{
                flex: 1,
                overflow: "auto",
                borderTop: isNarrow ? "none" : "1px solid var(--border-subtle)",
                borderLeft: isNarrow ? "1px solid var(--border-subtle)" : "none",
              }}
            >
              <ClusterTable />
            </div>
          </div>
        </div>
      ) : (
        <EmptyState />
      )}

      {/* Cross-domain drawer */}
      <AnimatePresence>
        {showCrossDomain && <CrossDomainDrawer key="crossdomain" />}
      </AnimatePresence>

      {/* Patent detail drawer — overlays everything */}
      <AnimatePresence>
        {selectedPatentId && <PatentDetail key={selectedPatentId} />}
      </AnimatePresence>
    </div>
  );
}
