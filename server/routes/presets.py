from fastapi import APIRouter, HTTPException
from server.state import state
from server.routes.search import SearchResponse
from src.presets import PRESETS, load_preset_result
from src.pipeline.fetch import patents_to_dataframe
from src.clustering.matrix import assignee_summary, build_cooccurrence_matrix

router = APIRouter()


@router.get("/presets")
def list_presets() -> list[str]:
    return list(PRESETS.keys())


@router.post("/presets/{name}", response_model=SearchResponse)
def load_preset(name: str):
    if name not in PRESETS:
        raise HTTPException(status_code=404, detail=f"Preset '{name}' not found")

    result, semantic = load_preset_result(name)
    state.clear()
    state.search_result = result
    state.dataframe = patents_to_dataframe(result.patents)
    state.assignee_summary = assignee_summary(result.patents)
    state.cooccurrence_matrix = build_cooccurrence_matrix(result.patents)

    if semantic is not None:
        state.semantic_result = semantic
    elif len(result.patents) >= 10:
        from src.semantic.pipeline import run_semantic_pipeline
        state.semantic_result = run_semantic_pipeline(result.patents)
    else:
        state.semantic_result = None

    return SearchResponse(
        status="ok",
        patent_count=result.fetched_count,
        cluster_count=state.semantic_result.n_clusters if state.semantic_result else 0,
        noise_count=state.semantic_result.n_noise if state.semantic_result else 0,
    )
