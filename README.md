# Patent Landscape Visualiser

A dashboard for exploring patent landscapes across deep tech domains. Built on the EPO OPS API, it fetches and analyses up to 1,000 patents per query and presents them across five views:

- **Assignee Landscape** — bubble chart of the most active filers, sized by patent count and coloured by primary CPC group. Quickly shows who dominates a space.
- **Filing Timeline** — stacked bar chart of patents filed per year, broken down by CPC group. Reveals whether a field is accelerating, plateauing, or consolidating.
- **Technology Tree** — sunburst chart of the CPC classification hierarchy, showing how patents distribute across sections, classes, and subclasses.
- **White Space Map** — heatmap of CPC subclass density, highlighting areas with sparse filings (opportunity) vs. crowded ones (competition).
- **Raw Data** — filterable table with country breakdown, downloadable as CSV.

## Demo

Seven pre-computed landscapes are available without any credentials:

- Additive Manufacturing (B33Y + B29C64)
- Lithium-Ion Batteries (H01M10/0525)
- Green Hydrogen (C25B1/04)
- CRISPR Gene Editing (C12N9/22)
- Quantum Computing (G06N10)
- Autonomous Vehicles (B60W60)
- Large Language Models (G06N3/04)

## Self-hosting with live search

Add your own EPO OPS credentials to unlock arbitrary keyword + CPC searches against the live API.

1. Clone the repo
2. Create a `.env` file:
   ```
   EPO_CONSUMER_KEY=your_key
   EPO_CONSUMER_SECRET=your_secret
   ```
3. Run with Docker Compose:
   ```
   docker compose up
   ```
   Then open [http://localhost:8501](http://localhost:8501).

Results are cached in `./cache` for 7 days.

## Local development

Requires Python 3.11+ and [uv](https://github.com/astral-sh/uv).

```bash
uv sync --extra dev
uv run streamlit run app.py
```

## Updating the pre-computed landscapes

```bash
# With EPO credentials in .env
python scripts/fetch_presets.py
git add presets_data/
git commit -m "Refresh preset landscape data"
git push
```

GitHub Actions will redeploy automatically on push to `main`.

## Stack

- [Streamlit](https://streamlit.io) — UI
- [EPO OPS API](https://developers.epo.org) — patent data
- [Plotly](https://plotly.com) — charts
- [Pydantic](https://docs.pydantic.dev) — data models
- [diskcache](https://grantjenks.com/docs/diskcache/) — query caching
- Docker + GCP Cloud Run — deployment
