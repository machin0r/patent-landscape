from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from server.routes import search, patents, clusters, scatter, timeline, whitespace, assignees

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
