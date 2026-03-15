import pandas as pd
import numpy as np
from src.api.models import PatentRecord
from src.clustering.cpc import truncate_to_group


def detect_cross_domain(
    patents: list[PatentRecord],
    labels: np.ndarray,
    cluster_labels: dict[int, dict],
) -> pd.DataFrame:
    """
    Find patents whose semantic cluster's dominant CPC group
    differs from the patent's own primary CPC group.

    Returns a DataFrame of mismatched patents with explanation.
    """
    rows = []

    for i, patent in enumerate(patents):
        cluster_id = labels[i]
        if cluster_id == -1:
            continue  # skip noise

        patent_primary_group = truncate_to_group(patent.cpc_codes[0]) if patent.cpc_codes else None
        cluster_cpc = cluster_labels.get(cluster_id, {}).get("cpc_group")

        if patent_primary_group and cluster_cpc and patent_primary_group != cluster_cpc:
            cluster_display = cluster_labels.get(cluster_id, {}).get("display_label", f"Cluster {cluster_id}")
            rows.append({
                "patent_id": patent.patent_id,
                "title": patent.title,
                "assignee": patent.assignees[0] if patent.assignees else "Unknown",
                "patent_cpc": patent_primary_group,
                "cluster_cpc": cluster_cpc,
                "cluster_label": cluster_display,
                "explanation": (
                    f"Classified as {patent_primary_group} but semantically "
                    f"clusters with {cluster_cpc} patents ({cluster_display})"
                ),
            })

    return pd.DataFrame(rows)
