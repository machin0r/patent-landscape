from fastapi import APIRouter, HTTPException
from server.state import state
from src.clustering.cpc import truncate_to_group
from collections import defaultdict

router = APIRouter()


@router.get("/timeline")
async def get_timeline_data():
    if not state.is_loaded:
        raise HTTPException(404, "No data loaded.")

    # Aggregate: year → cpc_group → count
    data: dict = defaultdict(lambda: defaultdict(int))
    for p in state.search_result.patents:
        if not p.filing_date:
            continue
        year = p.filing_date.year
        groups = set(truncate_to_group(c) for c in p.cpc_codes)
        for g in groups:
            data[year][g] += 1

    # Also aggregate by semantic cluster
    cluster_data: dict = defaultdict(lambda: defaultdict(int))
    if state.semantic_result:
        for i, p in enumerate(state.search_result.patents):
            if not p.filing_date:
                continue
            year = p.filing_date.year
            cluster_id = int(state.semantic_result.labels[i])
            label = state.semantic_result.cluster_labels.get(cluster_id, {}).get("display_label", "Unclustered")
            cluster_data[year][label] += 1

    return {
        "by_cpc": {year: dict(groups) for year, groups in sorted(data.items())},
        "by_cluster": {year: dict(clusters) for year, clusters in sorted(cluster_data.items())},
    }
