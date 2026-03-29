import { useState, useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { usePatentStore } from "../stores/usePatentStore";
import { Search, Loader2, Unplug, Plug } from "lucide-react";
import { EpoConnectModal } from "./EpoConnectModal";

export function SearchPanel() {
  const [query, setQuery] = useState("binder jetting");
  const [cpcCode, setCpcCode] = useState("");
  const [dateFrom, setDateFrom] = useState("2010-01-01");
  const [dateTo, setDateTo] = useState("2025-01-01");
  const [maxResults, setMaxResults] = useState(500);
  const [error, setError] = useState<string | null>(null);
  const [presetNames, setPresetNames] = useState<string[]>([]);
  const [selectedPreset, setSelectedPreset] = useState("");
  const [showEpoModal, setShowEpoModal] = useState(false);

  const epoKey = usePatentStore((s) => s.epoKey);
  const clearEpoCredentials = usePatentStore((s) => s.clearEpoCredentials);
  const hasEpoCredentials = !!epoKey;

  const { isLoading, hasData, patentCount, clusterCount, setLoading, setSearchResult, reset } =
    usePatentStore();
  const queryClient = useQueryClient();

  useEffect(() => {
    api.presets().then(setPresetNames).catch(() => {});
  }, []);

  const handleLoadPreset = async (name: string) => {
    if (!name) return;
    setError(null);
    setLoading(true);
    reset();
    queryClient.removeQueries();
    try {
      const res = await api.loadPreset(name);
      setSearchResult(res.patent_count, res.cluster_count);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load preset");
    } finally {
      setLoading(false);
      setSelectedPreset("");
    }
  };

  const handleSearch = async () => {
    if (!query.trim()) return;
    setError(null);
    setLoading(true);
    reset();
    queryClient.removeQueries();
    try {
      const res = await api.search({
        query,
        cpc_code: cpcCode || undefined,
        date_from: dateFrom,
        date_to: dateTo,
        max_results: maxResults,
      });
      setSearchResult(res.patent_count, res.cluster_count);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  };

  const inputStyle: React.CSSProperties = {
    background: "var(--bg-surface)",
    border: "1px solid var(--border-default)",
    borderRadius: "var(--radius-sm)",
    color: "var(--text-primary)",
    padding: "6px 10px",
    fontSize: "0.8125rem",
    outline: "none",
    height: "32px",
  };

  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: "12px",
        padding: "0 16px",
        height: "56px",
        flexWrap: "nowrap",
      }}
    >
      {/* Query — hero field */}
      <div style={{ flex: "1 1 220px", minWidth: 0 }}>
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSearch()}
          placeholder="Technology keyword…"
          style={{
            ...inputStyle,
            width: "100%",
            fontFamily: "var(--font-mono)",
            fontSize: "0.875rem",
          }}
        />
      </div>

      {/* CPC code */}
      <div style={{ flex: "0 0 110px" }}>
        <input
          type="text"
          value={cpcCode}
          onChange={(e) => setCpcCode(e.target.value)}
          placeholder="CPC code"
          style={{ ...inputStyle, width: "100%" }}
        />
      </div>

      {/* Date from */}
      <div style={{ flex: "0 0 130px" }}>
        <input
          type="date"
          value={dateFrom}
          onChange={(e) => setDateFrom(e.target.value)}
          style={{ ...inputStyle, width: "100%", colorScheme: "dark" }}
        />
      </div>

      {/* Date to */}
      <div style={{ flex: "0 0 130px" }}>
        <input
          type="date"
          value={dateTo}
          onChange={(e) => setDateTo(e.target.value)}
          style={{ ...inputStyle, width: "100%", colorScheme: "dark" }}
        />
      </div>

      {/* Max results */}
      <div style={{ flex: "0 0 72px", position: "relative" }}>
        <input
          type="number"
          value={maxResults}
          onChange={(e) => setMaxResults(Number(e.target.value))}
          min={10}
          max={5000}
          step={50}
          title={maxResults > 2000 ? "Large searches may take several minutes" : undefined}
          style={{
            ...inputStyle,
            width: "100%",
            fontFamily: "var(--font-mono)",
            borderColor: maxResults > 2000 ? "#f59e0b" : undefined,
          }}
        />
        {maxResults > 2000 && (
          <span
            style={{
              position: "absolute",
              right: -8,
              top: -6,
              fontSize: "0.625rem",
              color: "#f59e0b",
              fontFamily: "var(--font-mono)",
            }}
            title="Large searches may take several minutes"
          >
            ⚠
          </span>
        )}
      </div>

      {/* Search button */}
      <button
        onClick={handleSearch}
        disabled={isLoading || !query.trim()}
        style={{
          flex: "0 0 auto",
          display: "flex",
          alignItems: "center",
          gap: "6px",
          padding: "0 16px",
          height: "32px",
          background: isLoading ? "var(--bg-elevated)" : "var(--cluster-0)",
          border: "none",
          borderRadius: "var(--radius-sm)",
          color: "#fff",
          fontSize: "0.8125rem",
          fontFamily: "var(--font-mono)",
          fontWeight: 600,
          cursor: isLoading ? "not-allowed" : "pointer",
          opacity: !query.trim() ? 0.5 : 1,
          transition: "background 0.15s",
          whiteSpace: "nowrap",
        }}
      >
        {isLoading ? (
          <>
            <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} />
            Searching…
          </>
        ) : (
          <>
            <Search size={14} />
            Search
          </>
        )}
      </button>

      {/* EPO connect */}
      <button
        onClick={() => hasEpoCredentials ? clearEpoCredentials() : setShowEpoModal(true)}
        title={hasEpoCredentials ? "Disconnect EPO credentials" : "Connect your EPO OPS API credentials to enable search"}
        style={{
          flex: "0 0 auto",
          display: "flex",
          alignItems: "center",
          gap: "5px",
          padding: "0 10px",
          height: "32px",
          background: hasEpoCredentials ? "rgba(34,197,94,0.12)" : "var(--bg-surface)",
          border: `1px solid ${hasEpoCredentials ? "rgba(34,197,94,0.4)" : "var(--border-default)"}`,
          borderRadius: "var(--radius-sm)",
          color: hasEpoCredentials ? "#22c55e" : "var(--text-muted)",
          fontSize: "0.75rem",
          fontFamily: "var(--font-mono)",
          cursor: "pointer",
          whiteSpace: "nowrap",
          transition: "all 0.15s",
        }}
      >
        {hasEpoCredentials ? <Plug size={12} /> : <Unplug size={12} />}
        {hasEpoCredentials ? "EPO" : "Connect EPO"}
      </button>

      {showEpoModal && <EpoConnectModal onClose={() => setShowEpoModal(false)} />}

      {/* Preset loader */}
      {presetNames.length > 0 && (
        <div style={{ flex: "0 0 auto" }}>
          <select
            value={selectedPreset}
            onChange={(e) => handleLoadPreset(e.target.value)}
            disabled={isLoading}
            style={{
              ...inputStyle,
              width: "auto",
              cursor: isLoading ? "not-allowed" : "pointer",
              paddingRight: "24px",
            }}
          >
            <option value="" disabled>Load Preset ▾</option>
            {presetNames.map((name) => (
              <option key={name} value={name}>{name}</option>
            ))}
          </select>
        </div>
      )}

      {/* Status: result counts or error */}
      {error ? (
        <span
          style={{
            flex: "0 0 auto",
            fontSize: "0.75rem",
            fontFamily: "var(--font-mono)",
            color: "var(--density-crowded)",
            whiteSpace: "nowrap",
          }}
        >
          {error}
        </span>
      ) : hasData ? (
        <span
          style={{
            flex: "0 0 auto",
            fontSize: "0.75rem",
            fontFamily: "var(--font-mono)",
            color: "var(--text-muted)",
            whiteSpace: "nowrap",
          }}
        >
          <span style={{ color: "var(--text-secondary)" }}>{patentCount}</span> patents
          {clusterCount > 0 && (
            <>
              {" · "}
              <span style={{ color: "var(--text-secondary)" }}>{clusterCount}</span> clusters
            </>
          )}
        </span>
      ) : null}

      <style>{`
        @keyframes spin { to { transform: rotate(360deg); } }
        input[type="date"]::-webkit-calendar-picker-indicator { filter: invert(0.5); cursor: pointer; }
        input:focus { border-color: var(--cluster-0) !important; }
      `}</style>
    </div>
  );
}
