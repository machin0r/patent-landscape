import { useState } from "react";
import { usePatentStore } from "../stores/usePatentStore";

export function EpoConnectModal({ onClose }: { onClose: () => void }) {
  const setEpoCredentials = usePatentStore((s) => s.setEpoCredentials);
  const [key, setKey] = useState("");
  const [secret, setSecret] = useState("");

  const handleConnect = () => {
    if (!key.trim() || !secret.trim()) return;
    setEpoCredentials(key.trim(), secret.trim());
    onClose();
  };

  const inputStyle: React.CSSProperties = {
    width: "100%",
    background: "var(--bg-surface)",
    border: "1px solid var(--border-default)",
    borderRadius: "var(--radius-sm)",
    color: "var(--text-primary)",
    padding: "8px 10px",
    fontSize: "0.8125rem",
    fontFamily: "var(--font-mono)",
    outline: "none",
    boxSizing: "border-box",
  };

  return (
    <div
      onClick={onClose}
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(0,0,0,0.6)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        zIndex: 200,
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          background: "var(--bg-elevated)",
          border: "1px solid var(--border-default)",
          borderRadius: "var(--radius-md)",
          padding: "20px 24px",
          width: 360,
          maxWidth: "90vw",
        }}
      >
        <div
          style={{
            fontSize: "0.875rem",
            fontWeight: 600,
            color: "var(--text-primary)",
            marginBottom: 4,
          }}
        >
          Connect EPO Account
        </div>
        <div
          style={{
            fontSize: "0.75rem",
            color: "var(--text-muted)",
            marginBottom: 16,
            lineHeight: 1.5,
          }}
        >
          Enter your EPO OPS API credentials to enable search.{" "}
          <a
            href="https://developers.epo.org/"
            target="_blank"
            rel="noopener noreferrer"
            style={{ color: "var(--cluster-0)" }}
          >
            Register here
          </a>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <div>
            <label
              style={{
                display: "block",
                fontSize: "0.6875rem",
                fontFamily: "var(--font-mono)",
                color: "var(--text-muted)",
                marginBottom: 4,
                textTransform: "uppercase",
                letterSpacing: "0.04em",
              }}
            >
              Consumer Key
            </label>
            <input
              type="text"
              value={key}
              onChange={(e) => setKey(e.target.value)}
              placeholder="e.g. AbCdEf123..."
              style={inputStyle}
              autoFocus
            />
          </div>

          <div>
            <label
              style={{
                display: "block",
                fontSize: "0.6875rem",
                fontFamily: "var(--font-mono)",
                color: "var(--text-muted)",
                marginBottom: 4,
                textTransform: "uppercase",
                letterSpacing: "0.04em",
              }}
            >
              Consumer Secret
            </label>
            <input
              type="password"
              value={secret}
              onChange={(e) => setSecret(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleConnect()}
              placeholder="e.g. xYz789..."
              style={inputStyle}
            />
          </div>
        </div>

        <div
          style={{
            fontSize: "0.625rem",
            color: "var(--text-muted)",
            marginTop: 12,
            opacity: 0.7,
            lineHeight: 1.5,
          }}
        >
          Credentials are stored in your browser session only and cleared when you close this tab.
        </div>

        <div style={{ display: "flex", gap: 8, marginTop: 16, justifyContent: "flex-end" }}>
          <button
            onClick={onClose}
            style={{
              background: "none",
              border: "1px solid var(--border-default)",
              borderRadius: "var(--radius-sm)",
              color: "var(--text-muted)",
              padding: "6px 14px",
              fontSize: "0.8125rem",
              fontFamily: "var(--font-mono)",
              cursor: "pointer",
            }}
          >
            Cancel
          </button>
          <button
            onClick={handleConnect}
            disabled={!key.trim() || !secret.trim()}
            style={{
              background: "var(--cluster-0)",
              border: "none",
              borderRadius: "var(--radius-sm)",
              color: "#fff",
              padding: "6px 14px",
              fontSize: "0.8125rem",
              fontFamily: "var(--font-mono)",
              fontWeight: 600,
              cursor: !key.trim() || !secret.trim() ? "not-allowed" : "pointer",
              opacity: !key.trim() || !secret.trim() ? 0.5 : 1,
            }}
          >
            Connect
          </button>
        </div>
      </div>
    </div>
  );
}
