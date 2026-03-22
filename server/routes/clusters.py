from fastapi import APIRouter, HTTPException
from server.state import state
from src.clustering.cpc import truncate_to_group
from collections import Counter

router = APIRouter()


@router.get("/clusters")
async def get_clusters():
    if not state.semantic_result:
        raise HTTPException(404, "No semantic data.")

    sr = state.semantic_result
    patents = state.search_result.patents

    clusters = []
    for cluster_id, info in sr.cluster_labels.items():
        indices = [i for i, l in enumerate(sr.labels) if l == cluster_id]
        cluster_patents = [patents[i] for i in indices]

        assignee_counter: Counter = Counter()
        for p in cluster_patents:
            for a in p.assignees:
                assignee_counter[a] += 1

        filing_dates = [p.filing_date for p in cluster_patents if p.filing_date]

        clusters.append({
            "id": int(cluster_id),
            "label": info["display_label"],
            "cpc_group": info.get("cpc_group"),
            "keywords": info.get("keywords", []),
            "patent_count": len(cluster_patents),
            "top_assignees": [a for a, _ in assignee_counter.most_common(5)],
            "earliest": str(min(filing_dates)) if filing_dates else None,
            "latest": str(max(filing_dates)) if filing_dates else None,
        })

    return {"clusters": clusters, "noise_count": int(sr.n_noise)}


@router.get("/clusters/crossdomain")
async def get_crossdomain():
    if not state.semantic_result:
        raise HTTPException(404, "No semantic data.")

    sr = state.semantic_result
    patents = state.search_result.patents
    mismatches = []

    for i, p in enumerate(patents):
        cluster_id = int(sr.labels[i])
        if cluster_id == -1:
            continue
        patent_group = truncate_to_group(p.cpc_codes[0]) if p.cpc_codes else None
        cluster_group = sr.cluster_labels.get(cluster_id, {}).get("cpc_group")
        if patent_group and cluster_group and patent_group != cluster_group:
            mismatches.append({
                "patent_id": p.patent_id,
                "title": p.title,
                "assignee": p.assignees[0] if p.assignees else "Unknown",
                "patent_cpc": patent_group,
                "cluster_cpc": cluster_group,
                "cluster_label": sr.cluster_labels[cluster_id]["display_label"],
            })

    return {"mismatches": mismatches}
