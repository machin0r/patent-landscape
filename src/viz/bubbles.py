import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.clustering.cpc import label_with_code


def assignee_bubble_chart(summary_df: pd.DataFrame, min_patents: int = 1) -> go.Figure:
    """
    Bubble chart: one bubble per assignee.
    x = rank by patent count (spread across axis)
    y = patent count
    size = patent count
    color = primary CPC group
    hover = assignee, count, top groups, date range
    """
    if summary_df.empty:
        fig = go.Figure()
        fig.add_annotation(text="No data", xref="paper", yref="paper",
                           x=0.5, y=0.5, showarrow=False, font=dict(size=18))
        fig.update_layout(title="Assignee Landscape")
        return fig

    df = summary_df[summary_df["patent_count"] >= min_patents].copy().reset_index(drop=True)

    if df.empty:
        fig = go.Figure()
        fig.add_annotation(text="No assignees meet the minimum patent threshold",
                           xref="paper", yref="paper", x=0.5, y=0.5,
                           showarrow=False, font=dict(size=14))
        fig.update_layout(title="Assignee Landscape")
        return fig

    df = df.sort_values("patent_count", ascending=False).reset_index(drop=True)
    df["rank"] = df.index
    df["primary_group_label"] = df["primary_group"].apply(label_with_code)

    # Build hover text
    def _hover(row):
        groups = ", ".join(label_with_code(g) for g in row["top_groups"][:3]) if row["top_groups"] else "N/A"
        earliest = str(row["earliest_filing"])[:10] if row["earliest_filing"] else "?"
        latest = str(row["latest_filing"])[:10] if row["latest_filing"] else "?"
        return f"<b>{row['assignee']}</b><br>Patents: {row['patent_count']}<br>Top groups: {groups}<br>Active: {earliest} – {latest}"

    df["hover"] = df.apply(_hover, axis=1)

    fig = px.scatter(
        df,
        x="rank",
        y="patent_count",
        size="patent_count",
        color="primary_group_label",
        hover_name="assignee",
        custom_data=["hover"],
        size_max=60,
        title="Assignee Landscape",
        labels={"patent_count": "Patent Count", "primary_group_label": "Primary CPC Group"},
    )
    fig.update_traces(hovertemplate="%{customdata[0]}<extra></extra>")
    fig.update_layout(
        xaxis=dict(title="", showticklabels=False, showgrid=False),
        yaxis_title="Patent Count",
        showlegend=True,
        legend_title="Primary CPC Group",
    )
    return fig
