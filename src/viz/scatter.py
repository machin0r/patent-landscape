import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from src.api.models import PatentRecord
from src.clustering.cpc import truncate_to_group


def semantic_scatter(
    patents: list[PatentRecord],
    embeddings_2d: np.ndarray,
    labels: np.ndarray,
    cluster_labels: dict[int, dict],
    color_by: str = "cluster",  # "cluster" | "cpc_group" | "assignee" | "year"
) -> go.Figure:
    """
    2D scatter plot of patents in UMAP semantic space.

    color_by controls the colouring mode:
    - "cluster": semantic cluster assignment
    - "cpc_group": primary CPC group (compare CPC vs semantic)
    - "assignee": first assignee (see if competitors cluster together)
    - "year": filing year (see temporal evolution)
    """
    if not patents or embeddings_2d.shape[0] == 0:
        fig = go.Figure()
        fig.add_annotation(text="No data", xref="paper", yref="paper",
                           x=0.5, y=0.5, showarrow=False)
        return fig

    df = pd.DataFrame({
        "x": embeddings_2d[:, 0],
        "y": embeddings_2d[:, 1],
        "title": [p.title for p in patents],
        "patent_id": [p.patent_id for p in patents],
        "assignee": [p.assignees[0] if p.assignees else "Unknown" for p in patents],
        "filing_year": [p.filing_date.year if p.filing_date else None for p in patents],
        "cpc_group": [truncate_to_group(p.cpc_codes[0]) if p.cpc_codes else "None" for p in patents],
        "cluster_id": labels,
    })

    # Build cluster display labels
    df["cluster_label"] = df["cluster_id"].map(
        lambda cid: cluster_labels.get(cid, {}).get("display_label", "Noise")
        if cid != -1 else "Unclustered"
    )

    # Select colour column
    color_col = {
        "cluster": "cluster_label",
        "cpc_group": "cpc_group",
        "assignee": "assignee",
        "year": "filing_year",
    }.get(color_by, "cluster_label")

    fig = px.scatter(
        df,
        x="x",
        y="y",
        color=color_col,
        hover_name="title",
        hover_data={
            "patent_id": True,
            "assignee": True,
            "filing_year": True,
            "cpc_group": True,
            "cluster_label": True,
            "x": False,
            "y": False,
        },
        title="Semantic Patent Landscape",
    )

    # Style: hide axes (UMAP coordinates are meaningless in absolute terms)
    fig.update_layout(
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        legend_title=color_col.replace("_", " ").title(),
    )

    # Mark noise patents distinctly
    noise_mask = labels == -1
    if noise_mask.any():
        fig.add_trace(go.Scatter(
            x=embeddings_2d[noise_mask, 0],
            y=embeddings_2d[noise_mask, 1],
            mode="markers",
            marker=dict(color="lightgrey", size=5, symbol="x"),
            name="Unclustered",
            hoverinfo="skip",
        ))

    return fig
