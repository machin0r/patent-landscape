from fastapi import APIRouter, HTTPException, Query
from server.state import state
from server.routes._filters import apply_filters
from src.clustering.whitespace import compute_density, classify_density

router = APIRouter()


@router.get("/whitespace")
async def get_whitespace(
    level: str = "group",
    clusters: str | None = Query(None),
    assignees: str | None = Query(None),
    cpc_groups: str | None = Query(None),
    countries: str | None = Query(None),
):
    if not state.is_loaded:
        raise HTTPException(404, "No data loaded.")

    patents = state.search_result.patents
    indices = apply_filters(patents, state.semantic_result, clusters, assignees, cpc_groups, countries)
    filtered_patents = [patents[i] for i in indices]

    density = compute_density(filtered_patents, level=level)
    classification = classify_density(density)

    nodes = []
    for code, count in density.items():
        nodes.append({
            "id": code,
            "count": count,
            "density": classification.get(code, "unknown"),
            "section": code[0] if code else "",
        })

    links = []
    if state.cooccurrence_matrix is not None:
        matrix = state.cooccurrence_matrix
        for i, row_code in enumerate(matrix.index):
            for j, col_code in enumerate(matrix.columns):
                if i < j and matrix.iloc[i, j] > 0:
                    links.append({
                        "source": row_code,
                        "target": col_code,
                        "weight": int(matrix.iloc[i, j]),
                    })

    return {"nodes": nodes, "links": links}
