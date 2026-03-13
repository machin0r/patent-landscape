import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.clustering.cpc import truncate_to_group, label_with_code


def filing_timeline(df: pd.DataFrame, top_n_groups: int = 10) -> go.Figure:
    """
    Stacked bar chart: x = year, y = patent count, color = CPC group.
    Only shows the top_n_groups groups by total count; others are merged into "Other".
    df must have 'filing_year' and 'cpc_codes' columns.
    """
    if df.empty or "cpc_codes" not in df.columns:
        fig = go.Figure()
        fig.add_annotation(text="No data", xref="paper", yref="paper",
                           x=0.5, y=0.5, showarrow=False, font=dict(size=18))
        fig.update_layout(title="Patent Filing Timeline")
        return fig

    # Explode: one row per (patent × cpc_group), deduped within each patent
    rows = []
    for _, row in df.iterrows():
        year = row.get("filing_year")
        if pd.isna(year):
            continue
        seen: set[str] = set()
        for code in (row["cpc_codes"] or []):
            group = truncate_to_group(code)
            if group not in seen:
                rows.append({"filing_year": int(year), "cpc_group": group})
                seen.add(group)

    if not rows:
        fig = go.Figure()
        fig.add_annotation(text="No filing year data available",
                           xref="paper", yref="paper", x=0.5, y=0.5,
                           showarrow=False, font=dict(size=14))
        fig.update_layout(title="Patent Filing Timeline")
        return fig

    plot_df = pd.DataFrame(rows)
    counts = plot_df.groupby(["filing_year", "cpc_group"]).size().reset_index(name="count")

    # Keep only top_n_groups
    top_groups = (
        counts.groupby("cpc_group")["count"].sum()
        .nlargest(top_n_groups).index.tolist()
    )
    counts["cpc_group"] = counts["cpc_group"].where(
        counts["cpc_group"].isin(top_groups), other="Other"
    )
    counts = counts.groupby(["filing_year", "cpc_group"], as_index=False)["count"].sum()
    counts["cpc_group_label"] = counts["cpc_group"].apply(
        lambda g: label_with_code(g) if g != "Other" else "Other"
    )

    fig = px.bar(
        counts,
        x="filing_year",
        y="count",
        color="cpc_group_label",
        title="Patent Filing Timeline",
        labels={"filing_year": "Year", "count": "Patent Count", "cpc_group_label": "CPC Group"},
    )
    fig.update_layout(
        barmode="stack",
        xaxis=dict(dtick=1, tickangle=-45),
        legend_title="CPC Group",
    )
    return fig
