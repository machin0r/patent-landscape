from fastapi import APIRouter, HTTPException, Query
from server.state import state
from server.routes._filters import apply_filters
from src.clustering.cpc import truncate_to_group
from collections import defaultdict

router = APIRouter()


@router.get("/timeline")
async def get_timeline_data(
    clusters: str | None = Query(None),
    assignees: str | None = Query(None),
    cpc_groups: str | None = Query(None),
    countries: str | None = Query(None),
):
    if not state.is_loaded:
        raise HTTPException(404, "No data loaded.")

    patents = state.search_result.patents
    indices = apply_filters(patents, state.semantic_result, clusters, assignees, cpc_groups, countries)

    # Aggregate: year → cpc_group → count (primary CPC code only)
    data: dict = defaultdict(lambda: defaultdict(int))
    for i in indices:
        p = patents[i]
        if not p.filing_date or not p.cpc_codes:
            continue
        year = p.filing_date.year
        group = truncate_to_group(p.cpc_codes[0])
        data[year][group] += 1

    # Also aggregate by semantic cluster
    cluster_data: dict = defaultdict(lambda: defaultdict(int))
    if state.semantic_result:
        for i in indices:
            p = patents[i]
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
