import pandas as pd
import numpy as np
from src.api.models import PatentRecord
from collections import Counter


def cluster_summary_table(
    patents: list[PatentRecord],
    labels: np.ndarray,
    cluster_labels: dict[int, dict],
) -> pd.DataFrame:
    """
    Summary table: one row per cluster.
    Columns: label, patent count, top 3 assignees, date range, keywords.
    Returns a DataFrame suitable for st.dataframe().
    """
    rows = []
    unique_clusters = sorted(set(labels) - {-1})

    for cluster_id in unique_clusters:
        cluster_indices = [i for i, l in enumerate(labels) if l == cluster_id]
        cluster_patents = [patents[i] for i in cluster_indices]

        # Top assignees
        assignee_counter: Counter = Counter()
        for p in cluster_patents:
            for a in p.assignees:
                assignee_counter[a] += 1
        top_assignees = [a for a, _ in assignee_counter.most_common(3)]

        # Date range
        filing_dates = [p.filing_date for p in cluster_patents if p.filing_date]
        earliest = min(filing_dates) if filing_dates else None
        latest = max(filing_dates) if filing_dates else None

        info = cluster_labels.get(cluster_id, {})

        rows.append({
            "Cluster": cluster_id,
            "Label": info.get("display_label", f"Cluster {cluster_id}"),
            "Patents": len(cluster_patents),
            "Top Assignees": ", ".join(top_assignees),
            "Earliest Filing": earliest,
            "Latest Filing": latest,
            "Keywords": ", ".join(info.get("keywords", [])),
        })

    # Add noise row
    noise_count = int(np.sum(labels == -1))
    if noise_count > 0:
        rows.append({
            "Cluster": -1,
            "Label": "Unclustered (noise)",
            "Patents": noise_count,
            "Top Assignees": "",
            "Earliest Filing": None,
            "Latest Filing": None,
            "Keywords": "",
        })

    return pd.DataFrame(rows)
