from fastapi import APIRouter, HTTPException
from server.state import state
from src.clustering.cpc import truncate_to_group
from sklearn.neighbors import NearestNeighbors

router = APIRouter()


@router.get("/scatter")
async def get_scatter_data():
    if not state.is_loaded or state.semantic_result is None:
        raise HTTPException(404, "No data loaded. Run a search first.")

    patents = state.search_result.patents
    sr = state.semantic_result

    # Build cross-domain set for marking
    cross_domain_ids: set[str] = set()
    for i, p in enumerate(patents):
        cluster_id = int(sr.labels[i])
        if cluster_id == -1:
            continue
        patent_group = truncate_to_group(p.cpc_codes[0]) if p.cpc_codes else None
        cluster_group = sr.cluster_labels.get(cluster_id, {}).get("cpc_group")
        if patent_group and cluster_group and patent_group != cluster_group:
            cross_domain_ids.add(p.patent_id)

    points = []
    for i, p in enumerate(patents):
        points.append({
            "id": p.patent_id,
            "x": float(sr.embeddings_2d[i, 0]),
            "y": float(sr.embeddings_2d[i, 1]),
            "title": p.title,
            "assignee": p.assignees[0] if p.assignees else "Unknown",
            "assignees": p.assignees,
            "filing_year": p.filing_date.year if p.filing_date else None,
            "filing_date": str(p.filing_date) if p.filing_date else None,
            "cpc_group": truncate_to_group(p.cpc_codes[0]) if p.cpc_codes else None,
            "cpc_codes": p.cpc_codes,
            "cluster_id": int(sr.labels[i]),
            "cluster_label": sr.cluster_labels.get(int(sr.labels[i]), {}).get("display_label", "Unclustered"),
            "abstract": p.abstract,
            "is_cross_domain": p.patent_id in cross_domain_ids,
        })

    # Precompute nearest neighbours
    nn = NearestNeighbors(n_neighbors=min(6, len(patents)), metric="cosine")
    nn.fit(sr.embeddings)
    distances, indices = nn.kneighbors(sr.embeddings)

    neighbours = {}
    for i in range(len(patents)):
        neighbours[patents[i].patent_id] = [
            patents[int(j)].patent_id for j in indices[i][1:]
        ]

    return {
        "points": points,
        "clusters": {int(k): v for k, v in sr.cluster_labels.items()},
        "neighbours": neighbours,
    }
