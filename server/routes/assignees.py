from fastapi import APIRouter, HTTPException
from server.state import state
from src.clustering.cpc import truncate_to_group
from collections import Counter

router = APIRouter()


@router.get("/assignees")
async def get_assignees():
    if not state.is_loaded or state.assignee_summary is None:
        raise HTTPException(404, "No data loaded.")

    df = state.assignee_summary
    records = df.to_dict(orient="records")
    records.sort(key=lambda r: r.get("patent_count", 0), reverse=True)
    return {"assignees": records}


@router.get("/assignees/{name}")
async def get_assignee_detail(name: str):
    """
    Full detail for one assignee: their patents, CPC spread, timeline, cluster positions.
    Powers the assignee detail card.
    """
    if not state.is_loaded:
        raise HTTPException(404, "No data loaded.")

    patents = [p for p in state.search_result.patents if name in p.assignees]
    if not patents:
        raise HTTPException(404, f"Assignee '{name}' not found.")

    # CPC spread
    cpc_counter: Counter = Counter()
    for p in patents:
        for c in p.cpc_codes:
            cpc_counter[truncate_to_group(c)] += 1

    # Filing timeline
    year_counter: Counter = Counter()
    for p in patents:
        if p.filing_date:
            year_counter[p.filing_date.year] += 1

    # Cluster membership
    cluster_counter: Counter = Counter()
    if state.semantic_result:
        all_patents = state.search_result.patents
        for i, p in enumerate(all_patents):
            if name in p.assignees:
                cluster_counter[int(state.semantic_result.labels[i])] += 1

    return {
        "name": name,
        "patent_count": len(patents),
        "patents": [{"id": p.patent_id, "title": p.title, "filing_date": str(p.filing_date)} for p in patents],
        "cpc_spread": dict(cpc_counter.most_common(10)),
        "timeline": dict(sorted(year_counter.items())),
        "clusters": dict(cluster_counter),
    }
