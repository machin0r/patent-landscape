import { useEffect, useRef } from "react";
import Plotly from "plotly.js-dist-min";

interface PlotProps {
  data: any[];
  layout?: any;
  config?: any;
  style?: React.CSSProperties;
  useResizeHandler?: boolean;
  onRelayout?: (e: any) => void;
  onClick?: (e: any) => void;
  onHover?: (e: any) => void;
  onUnhover?: (e: any) => void;
  onSelected?: (e: any) => void;
}

export default function Plot({
  data,
  layout,
  config,
  style,
  useResizeHandler,
  onRelayout,
  onClick,
  onHover,
  onUnhover,
  onSelected,
}: PlotProps) {
  const divRef = useRef<HTMLDivElement>(null);

  // Initial render and data/layout/config updates
  useEffect(() => {
    if (!divRef.current) return;
    Plotly.react(divRef.current, data, layout ?? {}, config ?? {});
  }, [data, layout, config]);

  // Event handlers — re-register when callbacks change
  useEffect(() => {
    const el = divRef.current as any;
    if (!el) return;

    if (onRelayout) el.on("plotly_relayout", onRelayout);
    if (onClick) el.on("plotly_click", onClick);
    if (onHover) el.on("plotly_hover", onHover);
    if (onUnhover) el.on("plotly_unhover", onUnhover);
    if (onSelected) el.on("plotly_selected", onSelected);

    return () => {
      if (onRelayout) el.removeAllListeners?.("plotly_relayout");
      if (onClick) el.removeAllListeners?.("plotly_click");
      if (onHover) el.removeAllListeners?.("plotly_hover");
      if (onUnhover) el.removeAllListeners?.("plotly_unhover");
      if (onSelected) el.removeAllListeners?.("plotly_selected");
    };
  }, [onRelayout, onClick, onHover, onUnhover, onSelected]);

  // Resize handling
  useEffect(() => {
    if (!useResizeHandler || !divRef.current) return;
    const el = divRef.current;
    const observer = new ResizeObserver(() => Plotly.Plots.resize(el));
    observer.observe(el);
    return () => observer.disconnect();
  }, [useResizeHandler]);

  // Cleanup on unmount
  useEffect(() => {
    const el = divRef.current;
    return () => {
      if (el) Plotly.purge(el);
    };
  }, []);

  return <div ref={divRef} style={style} />;
}
