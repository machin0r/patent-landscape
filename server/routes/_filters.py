"""Shared filter logic for timeline and whitespace endpoints."""

from src.api.models import PatentRecord
from src.clustering.cpc import truncate_to_group


def apply_filters(
    patents: list[PatentRecord],
    semantic_result,
    clusters: str | None,
    assignees: str | None,
    cpc_groups: str | None,
    countries: str | None,
) -> list[int]:
    """Return indices of patents matching all active filters.

    Each filter param is a comma-separated string (or None = no filter).
    """
    cluster_set = set(int(c) for c in clusters.split(",") if c) if clusters else None
    assignee_set = set(a for a in assignees.split(",") if a) if assignees else None
    cpc_set = set(g for g in cpc_groups.split(",") if g) if cpc_groups else None
    country_set = set(c for c in countries.split(",") if c) if countries else None

    indices = []
    for i, p in enumerate(patents):
        if cluster_set is not None and semantic_result is not None:
            if int(semantic_result.labels[i]) not in cluster_set:
                continue
        if assignee_set is not None:
            primary = p.assignees[0] if p.assignees else "Unknown"
            if primary not in assignee_set:
                continue
        if cpc_set is not None:
            group = truncate_to_group(p.cpc_codes[0]) if p.cpc_codes else None
            if group not in cpc_set:
                continue
        if country_set is not None:
            country = p.patent_id[:2]
            if country not in country_set:
                continue
        indices.append(i)

    return indices
