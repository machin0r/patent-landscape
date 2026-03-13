import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.api.models import PatentRecord
from src.clustering.whitespace import compute_density, classify_density
from src.clustering.cpc import truncate_to_section, get_label


def whitespace_map(patents: list[PatentRecord], level: str = "group") -> go.Figure:
    """
    Treemap of CPC codes coloured by filing density.
    Red = crowded, Yellow = moderate, Green = sparse.
    """
    if not patents:
        fig = go.Figure()
        fig.add_annotation(text="No data", xref="paper", yref="paper",
                           x=0.5, y=0.5, showarrow=False, font=dict(size=18))
        fig.update_layout(title="White Space Map")
        return fig

    density = compute_density(patents, level=level)

    if not density:
        fig = go.Figure()
        fig.add_annotation(text="No CPC codes in dataset",
                           xref="paper", yref="paper", x=0.5, y=0.5,
                           showarrow=False, font=dict(size=14))
        fig.update_layout(title="White Space Map")
        return fig

    classification = classify_density(density)

    rows = []
    for code, count in density.items():
        section = code[0] if code else "?"
        label = get_label(code)
        rows.append({
            "code": code,
            "label": label if label != code else code,
            "count": count,
            "density": classification.get(code, "unknown"),
            "section": section,
        })

    df = pd.DataFrame(rows)

    color_map = {
        "crowded": "#d32f2f",
        "moderate": "#fbc02d",
        "sparse": "#388e3c",
        "unknown": "#9e9e9e",
    }

    fig = px.treemap(
        df,
        path=["section", "code"],
        values="count",
        color="density",
        color_discrete_map=color_map,
        title=f"White Space Map — Patent Density by CPC {level.capitalize()}",
        hover_data={"count": True, "density": True, "label": True},
    )
    fig.update_traces(
        hovertemplate="<b>%{label}</b><br>Patents: %{value}<br>Density: %{color}<extra></extra>"
    )
    fig.update_layout(
        legend_title="Density",
        margin=dict(t=50, l=10, r=10, b=10),
    )
    return fig
