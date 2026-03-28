import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState, useCallback } from "react";
import * as d3 from "d3";
import { api } from "../api/client";
import type { WhitespaceNode } from "../api/client";
import { usePatentStore } from "../stores/usePatentStore";

// ─── Types ─────────────────────────────────────────────────────────────────

interface SimNode extends WhitespaceNode {
  x: number;
  y: number;
  vx: number;
  vy: number;
  fx: number | null;
  fy: number | null;
}

interface SimLink {
  source: SimNode;
  target: SimNode;
  weight: number;
}

// ─── Constants ─────────────────────────────────────────────────────────────

const DENSITY_COLOR: Record<string, string> = {
  crowded: "#ef4444",
  moderate: "#f59e0b",
  sparse: "#22c55e",
  unknown: "#55556a",
};

const MAX_NODES = 50; // keep graph readable

function densityColor(d: string): string {
  return DENSITY_COLOR[d] ?? DENSITY_COLOR.unknown;
}

// ─── Main component ────────────────────────────────────────────────────────

export function WhiteSpaceMap() {
  const hasData = usePatentStore((s) => s.hasData);
  const selectedCpcGroups = usePatentStore((s) => s.selectedCpcGroups);
  const setSelectedCpcGroups = usePatentStore((s) => s.setSelectedCpcGroups);

  const containerRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const positionsRef = useRef<Map<string, { x: number; y: number }>>(new Map());
  const [dims, setDims] = useState({ w: 0, h: 0 });
  const [tooltip, setTooltip] = useState<{
    x: number;
    y: number;
    node: WhitespaceNode;
  } | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["whitespace"],
    queryFn: () => api.whitespace(),
    enabled: hasData,
    retry: false,
    staleTime: Infinity,
  });

  // ── ResizeObserver ────────────────────────────────────────────────────
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const obs = new ResizeObserver((entries) => {
      const { width, height } = entries[0].contentRect;
      if (width > 0 && height > 0) setDims({ w: width, h: height });
    });
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  // ── Build simulation ──────────────────────────────────────────────────
  useEffect(() => {
    if (!data || !svgRef.current || dims.w === 0 || dims.h === 0) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    // Filter to top MAX_NODES nodes by count
    const prev = positionsRef.current;
    const topNodes: SimNode[] = [...data.nodes]
      .sort((a, b) => b.count - a.count)
      .slice(0, MAX_NODES)
      .map((n) => {
        const cached = prev.get(n.id);
        return {
          ...n,
          x: cached ? cached.x : dims.w / 2 + (Math.random() - 0.5) * 40,
          y: cached ? cached.y : dims.h / 2 + (Math.random() - 0.5) * 40,
          vx: 0, vy: 0, fx: null, fy: null,
        };
      });

    const nodeIds = new Set(topNodes.map((n) => n.id));

    // Only keep links where both endpoints are shown
    const links: SimLink[] = data.links
      .filter((l) => nodeIds.has(l.source as string) && nodeIds.has(l.target as string))
      .map((l) => ({ ...(l as any), weight: l.weight }));

    // Scales
    const maxCount = d3.max(topNodes, (d) => d.count) ?? 1;
    const rScale = d3.scaleSqrt().domain([0, maxCount]).range([5, 28]);

    const maxWeight = d3.max(links, (d) => d.weight) ?? 1;
    const wScale = d3.scaleLinear().domain([1, maxWeight]).range([0.5, 3]);

    // ── Force simulation ────────────────────────────────────────────────
    const extent = Math.min(dims.w, dims.h);

    const sim = d3
      .forceSimulation<SimNode>(topNodes)
      .force(
        "link",
        d3
          .forceLink<SimNode, SimLink>(links)
          .id((d) => d.id)
          .strength(0.2)
          .distance((d) => {
            const s = d.source as SimNode;
            const t = d.target as SimNode;
            return rScale(s.count) + rScale(t.count) + 30;
          })
      )
      .force("charge", d3.forceManyBody<SimNode>().strength(-160).distanceMax(extent * 0.35))
      .force("center", d3.forceCenter(dims.w / 2, dims.h / 2).strength(0.05))
      .force(
        "collision",
        d3.forceCollide<SimNode>().radius((d) => rScale(d.count) + 6)
      );

    // ── SVG layers ──────────────────────────────────────────────────────
    const linkLayer = svg.append("g").attr("class", "links");
    const nodeLayer = svg.append("g").attr("class", "nodes");

    // ── Links ───────────────────────────────────────────────────────────
    const opScale = d3.scaleLinear().domain([1, maxWeight]).range([0.06, 0.25]);
    const linkEls = linkLayer
      .selectAll<SVGLineElement, SimLink>("line")
      .data(links)
      .enter()
      .append("line")
      .attr("stroke", (d) => `rgba(255,255,255,${opScale(d.weight)})`)
      .attr("stroke-width", (d) => wScale(d.weight));

    // ── Nodes (group: circle + label) ───────────────────────────────────
    const nodeEls = nodeLayer
      .selectAll<SVGGElement, SimNode>("g")
      .data(topNodes)
      .enter()
      .append("g")
      .attr("cursor", "pointer");

    // Circle fill
    nodeEls
      .append("circle")
      .attr("class", "node-circle")
      .attr("r", (d) => rScale(d.count))
      .attr("fill", (d) => densityColor(d.density) + "22")
      .attr("stroke", (d) => densityColor(d.density))
      .attr("stroke-width", 1);

    // Label — shown only when node is large enough
    nodeEls
      .append("text")
      .attr("class", "node-label")
      .attr("text-anchor", "middle")
      .attr("dominant-baseline", "middle")
      .attr("font-family", "IBM Plex Mono, monospace")
      .attr("pointer-events", "none")
      .text((d) => d.section?.slice(0, 12) ?? d.id)
      .each(function (d) {
        const r = rScale(d.count);
        const fontSize = Math.min(r * 0.55, 9);
        d3.select(this)
          .attr("font-size", fontSize)
          .attr("fill", densityColor(d.density))
          .attr("opacity", r >= 14 ? 0.9 : 0);
      });

    // ── Apply current selection state (survives dims-triggered rebuilds) ─
    const currentSelection = usePatentStore.getState().selectedCpcGroups;
    nodeEls.each(function (d) {
      const isSelected = currentSelection.includes(d.id);
      d3.select(this)
        .select("circle")
        .attr("stroke", isSelected ? "#ffffff" : densityColor(d.density))
        .attr("stroke-width", isSelected ? 2.5 : 1);
    });

    // ── Drag ─────────────────────────────────────────────────────────────
    const dragBehavior = d3
      .drag<SVGGElement, SimNode>()
      .on("start", (event, d) => {
        if (!event.active) sim.alphaTarget(0.1).restart();
        d.fx = d.x;
        d.fy = d.y;
      })
      .on("drag", (event, d) => {
        d.fx = event.x;
        d.fy = event.y;
      })
      .on("end", (event, d) => {
        if (!event.active) sim.alphaTarget(0);
        d.fx = null;
        d.fy = null;
      });

    nodeEls.call(dragBehavior);

    // ── Hover ─────────────────────────────────────────────────────────────
    nodeEls
      .on("mouseenter", (event, d) => {
        d3.select(event.currentTarget)
          .select("circle")
          .attr("fill", densityColor(d.density) + "44");
        setTooltip({ x: event.clientX, y: event.clientY, node: d });
      })
      .on("mousemove", (event, d) => {
        setTooltip({ x: event.clientX, y: event.clientY, node: d });
      })
      .on("mouseleave", (event, d) => {
        d3.select(event.currentTarget)
          .select("circle")
          .attr("fill", densityColor(d.density) + "22");
        setTooltip(null);
      });

    // ── Click ─────────────────────────────────────────────────────────────
    nodeEls.on("click", (_event, d) => {
      const current = usePatentStore.getState().selectedCpcGroups;
      usePatentStore.getState().setSelectedCpcGroups(
        current.includes(d.id) ? current.filter((g) => g !== d.id) : [...current, d.id]
      );
    });

    // ── Tick ──────────────────────────────────────────────────────────────
    sim.on("tick", () => {
      // Clamp nodes to SVG bounds and cache positions
      for (const d of topNodes) {
        const r = rScale(d.count);
        d.x = Math.max(r, Math.min(dims.w - r, d.x));
        d.y = Math.max(r, Math.min(dims.h - r, d.y));
        positionsRef.current.set(d.id, { x: d.x, y: d.y });
      }

      linkEls
        .attr("x1", (d) => d.source.x)
        .attr("y1", (d) => d.source.y)
        .attr("x2", (d) => d.target.x)
        .attr("y2", (d) => d.target.y);

      nodeEls.attr("transform", (d) => `translate(${d.x},${d.y})`);
    });

    return () => {
      sim.stop();
    };
  }, [data, dims]);

  // ── Update selected highlights (separate from simulation) ─────────────
  useEffect(() => {
    if (!svgRef.current) return;
    d3.select(svgRef.current)
      .selectAll<SVGGElement, SimNode>("g.nodes > g")
      .each(function (d) {
        const isSelected = selectedCpcGroups.includes(d.id);
        d3.select(this)
          .select("circle")
          .attr("stroke", isSelected ? "#ffffff" : densityColor(d.density))
          .attr("stroke-width", isSelected ? 2.5 : 1);
      });
  }, [selectedCpcGroups]);

  // ── Legend ────────────────────────────────────────────────────────────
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

      {/* Graph area */}
      <div ref={containerRef} style={{ flex: 1, position: "relative", overflow: "hidden" }}>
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
          <svg
            ref={svgRef}
            width={dims.w}
            height={dims.h}
            style={{ display: "block" }}
          />
        )}

        {/* Tooltip */}
        {tooltip && (
          <div
            style={{
              position: "fixed",
              left: tooltip.x + 12,
              top: tooltip.y - 10,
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
