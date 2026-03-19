#!/usr/bin/env bash
# Start the Patent Landscape Visualiser (FastAPI backend + React frontend)
# Usage: bash start.sh

set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ── Backend ─────────────────────────────────────────────────────────────────
echo "Starting FastAPI backend on http://localhost:8000 ..."
cd "$ROOT"
uvicorn server.main:app --reload --port 8000 &
BACKEND_PID=$!

# ── Frontend ─────────────────────────────────────────────────────────────────
echo "Starting React frontend on http://localhost:5173 ..."
cd "$ROOT/frontend"
npm run dev &
FRONTEND_PID=$!

# ── Cleanup on exit ───────────────────────────────────────────────────────────
cleanup() {
  echo ""
  echo "Shutting down..."
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo ""
echo "Both servers running. Open http://localhost:5173"
echo "Press Ctrl+C to stop."
echo ""

wait
