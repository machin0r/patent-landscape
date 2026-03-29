# Patent Landscape Visualiser

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Open-64ffda)](https://patentscape.machinor.systems/)
![Python](https://img.shields.io/badge/python-3.11+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)
![React](https://img.shields.io/badge/React-18-61DAFB)
![D3](https://img.shields.io/badge/D3-v7-f9a03c)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178c6)

A Mission Control-style dashboard for exploring patent landscapes across deep tech domains. Built on the EPO OPS API — fetches, clusters, and semantically embeds up to 5,000 patents per query and presents them across an interactive, cross-filtered interface.

## Quick Start (React + FastAPI)

### Prerequisites

- Python 3.11+ and [uv](https://github.com/astral-sh/uv)
- Node.js 18+

### Setup

```bash
# 1. Add EPO API credentials
cp .env.example .env   # fill in EPO_CONSUMER_KEY and EPO_CONSUMER_SECRET

# 2. Install Python dependencies
uv pip install -e ".[dev]"

# 3. Install frontend dependencies
cd frontend && npm install && cd ..

# 4. Start both servers
bash start.sh
```

Open **http://localhost:5173**

### Manual start (two terminals)

```bash
# Terminal 1 — backend
uvicorn server.main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend && npm run dev
```

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  React + TypeScript  (Vite, port 5173)                  │
│  Plotly · D3 · Zustand · TanStack Query · framer-motion │
└────────────────────────┬────────────────────────────────┘
                         │  /api/*  (dev proxy)
┌────────────────────────▼────────────────────────────────┐
│  FastAPI  (port 8000)                                    │
│  search · scatter · timeline · assignees                 │
│  clusters · whitespace · patents                         │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│  Python pipeline  (src/)                                 │
│  EPO OPS → fetch → parse → cache → CPC cluster          │
│  → sentence-transformers → UMAP → HDBSCAN → label       │
└─────────────────────────────────────────────────────────┘
```

**Key design decisions:**

- **Zustand store** is the single source of truth for all filters. Every click on the scatter plot, assignee panel, cluster table, or timeline writes to the store; all views update simultaneously.
- **TanStack Query** with `staleTime: Infinity` — data is fetched once per search and cached. The `hasData` flag flips to unmount/remount panels, which is the cache-invalidation mechanism.
- **Filter = dim, not hide** — filtered-out scatter points fade to 5% opacity; the full landscape shape is always visible.
- **Lazy semantic imports** — `umap-learn` and `hdbscan` are imported inside the route handler body to avoid numba/NumPy 2.x incompatibility at startup.

## Views

| View | Description |
|------|-------------|
| Semantic scatter | UMAP 2D projection coloured by cluster / CPC / assignee / year. Pan, zoom, lasso-select. |
| Filing timeline | Stacked area chart by CPC group or cluster. Brush x-axis to filter by year range. |
| Technology space | Density grid of CPC subclasses coloured by filing density (sparse → crowded). |
| Assignee panel | Ranked assignee cards with sparklines. Expand to detail view with charts and patent list. |
| Cluster table | Semantic cluster summary with cross-domain badges. Click to filter scatter. |
| Patent detail | Slide-in drawer: abstract, CPC chips, similar patents, Espacenet link. |
| Cross-domain | Patents where semantic cluster disagrees with CPC classification. |

## Keyboard shortcuts

| Key | Action |
|-----|--------|
| `/` | Focus search input |
| `Esc` | Close drawer |
| `1` | Colour scatter by cluster |
| `2` | Colour scatter by CPC group |
| `3` | Colour scatter by assignee |
| `4` | Colour scatter by filing year |

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/search` | Run full pipeline; store results in memory |
| `GET` | `/api/scatter` | UMAP points + cluster info + nearest neighbours |
| `GET` | `/api/timeline` | Year × group counts (CPC and cluster breakdowns) |
| `GET` | `/api/assignees` | Ranked assignee list |
| `GET` | `/api/assignees/{name}` | Full detail: timeline, CPC spread, patent list |
| `GET` | `/api/clusters` | Cluster summaries with keywords and date ranges |
| `GET` | `/api/clusters/crossdomain` | Patents with CPC/semantic mismatch |
| `GET` | `/api/whitespace` | CPC density nodes + co-occurrence links |
| `GET` | `/api/patents/{id}` | Single patent record |

---

## Legacy: Streamlit app

The original Streamlit dashboard (`app.py`) is kept for reference and uses the same `src/` pipeline.

### Pre-computed landscapes (no credentials needed)

Seven preset datasets ship with the repo and load instantly:

- Additive Manufacturing (B33Y + B29C64)
- Lithium-Ion Batteries (H01M10/0525)
- Green Hydrogen (C25B1/04)
- CRISPR Gene Editing (C12N9/22)
- Quantum Computing (G06N10)
- Autonomous Vehicles (B60W60)
- Large Language Models (G06N3/04)

### Docker (Streamlit only)

```bash
docker compose up
# then open http://localhost:8501
```

### Updating pre-computed landscapes

```bash
python scripts/fetch_presets.py
git add presets_data/
git commit -m "Refresh preset landscape data"
git push
```

---

## Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript, Vite |
| Charts | Plotly.js, D3 v7 |
| State | Zustand, TanStack Query |
| Animation | framer-motion |
| Backend | FastAPI, uvicorn |
| Semantic pipeline | sentence-transformers, umap-learn, hdbscan |
| Data source | EPO OPS API |
| Caching | diskcache (7-day TTL) |
| Data models | Pydantic v2 |
