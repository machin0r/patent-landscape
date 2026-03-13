import pytest
import pandas as pd
from datetime import date
import plotly.graph_objects as go
from src.api.models import PatentRecord
from src.clustering.matrix import assignee_summary
from src.pipeline.fetch import patents_to_dataframe
from src.viz.bubbles import assignee_bubble_chart
from src.viz.timeline import filing_timeline
from src.viz.tree import technology_tree
from src.viz.whitespace import whitespace_map


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_patent(patent_id, assignees, cpc_codes, filing_date=None, title=None):
    return PatentRecord(
        patent_id=patent_id,
        title=title or f"Patent {patent_id}",
        assignees=assignees,
        cpc_codes=cpc_codes,
        filing_date=filing_date,
    )


SAMPLE_PATENTS = [
    make_patent("EP1", ["ACME"], ["B29C64/153", "B33Y10/00"], date(2019, 3, 1)),
    make_patent("EP2", ["ACME"], ["B29C64/999"], date(2020, 6, 15)),
    make_patent("EP3", ["GLOBO"], ["B33Y10/00", "H01L21/027"], date(2021, 1, 20)),
    make_patent("EP4", ["INNOVATE"], ["B22F10/14"], date(2021, 9, 5)),
    make_patent("EP5", ["ACME", "GLOBO"], ["B29C64/153"], date(2022, 4, 30)),
]


def make_summary():
    return assignee_summary(SAMPLE_PATENTS)


def make_df():
    return patents_to_dataframe(SAMPLE_PATENTS)


# ---------------------------------------------------------------------------
# assignee_bubble_chart
# ---------------------------------------------------------------------------

def test_bubble_chart_returns_figure():
    fig = assignee_bubble_chart(make_summary())
    assert isinstance(fig, go.Figure)


def test_bubble_chart_has_traces():
    fig = assignee_bubble_chart(make_summary())
    assert len(fig.data) > 0


def test_bubble_chart_min_patents_filter():
    fig_all = assignee_bubble_chart(make_summary(), min_patents=1)
    fig_filtered = assignee_bubble_chart(make_summary(), min_patents=3)
    # With min_patents=3 only ACME (3 patents) qualifies
    total_points_all = sum(len(t.x) for t in fig_all.data if hasattr(t, "x") and t.x is not None)
    total_points_filtered = sum(len(t.x) for t in fig_filtered.data if hasattr(t, "x") and t.x is not None)
    assert total_points_filtered <= total_points_all


def test_bubble_chart_empty_dataframe():
    fig = assignee_bubble_chart(pd.DataFrame())
    assert isinstance(fig, go.Figure)
    # Should have a "No data" annotation
    assert any("No data" in a.text for a in fig.layout.annotations)


def test_bubble_chart_all_filtered_out():
    fig = assignee_bubble_chart(make_summary(), min_patents=999)
    assert isinstance(fig, go.Figure)
    assert len(fig.layout.annotations) > 0


# ---------------------------------------------------------------------------
# filing_timeline
# ---------------------------------------------------------------------------

def test_timeline_returns_figure():
    fig = filing_timeline(make_df())
    assert isinstance(fig, go.Figure)


def test_timeline_has_bar_traces():
    fig = filing_timeline(make_df())
    assert any(isinstance(t, go.Bar) for t in fig.data)


def test_timeline_empty_df():
    fig = filing_timeline(pd.DataFrame())
    assert isinstance(fig, go.Figure)
    assert any("No data" in a.text for a in fig.layout.annotations)


def test_timeline_no_filing_years():
    patents = [make_patent("EP1", ["A"], ["B29C64/153"])]  # no filing_date
    df = patents_to_dataframe(patents)
    fig = filing_timeline(df)
    assert isinstance(fig, go.Figure)


def test_timeline_top_n_groups_limits_legend():
    fig = filing_timeline(make_df(), top_n_groups=2)
    assert isinstance(fig, go.Figure)
    # With top_n=2, legend should contain at most 3 entries (2 groups + "Other")
    legend_names = [t.name for t in fig.data]
    assert len(legend_names) <= 3


# ---------------------------------------------------------------------------
# technology_tree
# ---------------------------------------------------------------------------

def test_tree_returns_figure():
    fig = technology_tree(SAMPLE_PATENTS)
    assert isinstance(fig, go.Figure)


def test_tree_has_sunburst_trace():
    fig = technology_tree(SAMPLE_PATENTS)
    assert any(isinstance(t, go.Sunburst) for t in fig.data)


def test_tree_section_filter():
    fig = technology_tree(SAMPLE_PATENTS, selected_section="B")
    assert isinstance(fig, go.Figure)
    # Should have data since B-section patents exist
    assert len(fig.data) > 0


def test_tree_section_filter_no_match():
    fig = technology_tree(SAMPLE_PATENTS, selected_section="D")
    assert isinstance(fig, go.Figure)
    assert len(fig.layout.annotations) > 0


def test_tree_empty_patents():
    fig = technology_tree([])
    assert isinstance(fig, go.Figure)
    assert any("No data" in a.text for a in fig.layout.annotations)


def test_tree_patents_no_cpc():
    patents = [make_patent("EP1", ["ACME"], [])]
    fig = technology_tree(patents)
    assert isinstance(fig, go.Figure)
    assert len(fig.layout.annotations) > 0


# ---------------------------------------------------------------------------
# whitespace_map
# ---------------------------------------------------------------------------

def test_whitespace_returns_figure():
    fig = whitespace_map(SAMPLE_PATENTS)
    assert isinstance(fig, go.Figure)


def test_whitespace_has_treemap_trace():
    fig = whitespace_map(SAMPLE_PATENTS)
    assert any(isinstance(t, go.Treemap) for t in fig.data)


def test_whitespace_group_level():
    fig = whitespace_map(SAMPLE_PATENTS, level="group")
    assert isinstance(fig, go.Figure)
    assert len(fig.data) > 0


def test_whitespace_subclass_level():
    fig = whitespace_map(SAMPLE_PATENTS, level="subclass")
    assert isinstance(fig, go.Figure)
    assert len(fig.data) > 0


def test_whitespace_empty_patents():
    fig = whitespace_map([])
    assert isinstance(fig, go.Figure)
    assert any("No data" in a.text for a in fig.layout.annotations)


def test_whitespace_no_cpc_codes():
    patents = [make_patent("EP1", ["ACME"], [])]
    fig = whitespace_map(patents)
    assert isinstance(fig, go.Figure)
    assert len(fig.layout.annotations) > 0
