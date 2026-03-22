import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from server.routes import search, patents, clusters, scatter, timeline, whitespace, assignees, presets

app = FastAPI(title="Patent Landscape API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(search.router, prefix="/api")
app.include_router(patents.router, prefix="/api")
app.include_router(clusters.router, prefix="/api")
app.include_router(scatter.router, prefix="/api")
app.include_router(timeline.router, prefix="/api")
app.include_router(whitespace.router, prefix="/api")
app.include_router(assignees.router, prefix="/api")
app.include_router(presets.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok"}


_dist = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.isdir(_dist):
    app.mount("/", StaticFiles(directory=_dist, html=True), name="frontend")
