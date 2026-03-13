import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.api.models import PatentRecord
from src.clustering.cpc import (
    truncate_to_section, truncate_to_class,
    truncate_to_subclass, truncate_to_group,
    CPC_SECTIONS,
)


def technology_tree(patents: list[PatentRecord], selected_section: str | None = None) -> go.Figure:
    """
    Sunburst chart of CPC hierarchy: Section → Class → Subclass → Group.
    Node size = patent count at that level (each patent counted once per unique group).
    """
    if not patents:
        fig = go.Figure()
        fig.add_annotation(text="No data", xref="paper", yref="paper",
                           x=0.5, y=0.5, showarrow=False, font=dict(size=18))
        fig.update_layout(title="Technology Classification Tree")
        return fig

    rows = []
    for p in patents:
        seen: set[str] = set()
        for code in p.cpc_codes:
            group = truncate_to_group(code)
            if group in seen:
                continue
            seen.add(group)
            section = truncate_to_section(code)
            cls = truncate_to_class(code)
            subclass = truncate_to_subclass(code)
            section_label = f"{section} – {CPC_SECTIONS.get(section, section)}"
            rows.append({
                "section": section_label,
                "class": cls,
                "subclass": subclass,
                "group": group,
            })

    if not rows:
        fig = go.Figure()
        fig.add_annotation(text="No CPC codes in dataset",
                           xref="paper", yref="paper", x=0.5, y=0.5,
                           showarrow=False, font=dict(size=14))
        fig.update_layout(title="Technology Classification Tree")
        return fig

    df = pd.DataFrame(rows)

    if selected_section:
        section_label = f"{selected_section} – {CPC_SECTIONS.get(selected_section, selected_section)}"
        df = df[df["section"] == section_label]
        if df.empty:
            fig = go.Figure()
            fig.add_annotation(text=f"No patents in section {selected_section}",
                               xref="paper", yref="paper", x=0.5, y=0.5,
                               showarrow=False, font=dict(size=14))
            fig.update_layout(title="Technology Classification Tree")
            return fig

    fig = px.sunburst(
        df,
        path=["section", "class", "subclass", "group"],
        title="Technology Classification Tree",
    )
    fig.update_traces(hovertemplate="<b>%{label}</b><br>Count: %{value}<extra></extra>")
    return fig
