from fastapi import APIRouter, Header
from pydantic import BaseModel
from server.state import state
from src.api.models import SearchQuery
from src.pipeline.fetch import fetch_patents, patents_to_dataframe
from src.clustering.matrix import assignee_summary, build_cooccurrence_matrix

router = APIRouter()


class SearchRequest(BaseModel):
    query: str
    cpc_code: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    max_results: int = 500


class SearchResponse(BaseModel):
    status: str
    patent_count: int
    cluster_count: int
    noise_count: int


@router.post("/search", response_model=SearchResponse)
async def run_search(
    req: SearchRequest,
    x_epo_key: str | None = Header(None),
    x_epo_secret: str | None = Header(None),
):
    search_query = SearchQuery(
        query=req.query,
        cpc_code=req.cpc_code,
        date_from=req.date_from,
        date_to=req.date_to,
        max_results=req.max_results,
    )

    state.clear()
    result = await fetch_patents(
        search_query,
        epo_consumer_key=x_epo_key,
        epo_consumer_secret=x_epo_secret,
    )
    state.search_result = result
    state.dataframe = patents_to_dataframe(result.patents)
    state.assignee_summary = assignee_summary(result.patents)
    state.cooccurrence_matrix = build_cooccurrence_matrix(result.patents)

    if len(result.patents) >= 10:
        from src.semantic.pipeline import run_semantic_pipeline
        semantic = run_semantic_pipeline(result.patents)
        state.semantic_result = semantic
    else:
        state.semantic_result = None

    return SearchResponse(
        status="ok",
        patent_count=result.fetched_count,
        cluster_count=state.semantic_result.n_clusters if state.semantic_result else 0,
        noise_count=state.semantic_result.n_noise if state.semantic_result else 0,
    )
