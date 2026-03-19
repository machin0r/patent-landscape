import pytest
import numpy as np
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
from src.viz.scatter import semantic_scatter
from src.viz.cluster_table import cluster_summary_table
from src.viz.crossdomain import detect_cross_domain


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


# ---------------------------------------------------------------------------
# Shared helpers for semantic viz tests
# ---------------------------------------------------------------------------

def make_semantic_patents():
    return [
        make_patent("EP1", ["ACME"], ["B29C64/153"], date(2019, 3, 1), "Binder Jetting Process"),
        make_patent("EP2", ["ACME"], ["B29C64/999"], date(2020, 6, 15), "Powder Bed Method"),
        make_patent("EP3", ["GLOBO"], ["B33Y10/00"], date(2021, 1, 20), "Laser Sintering"),
        make_patent("EP4", ["INNOVATE"], ["B22F10/14"], date(2021, 9, 5), "Metal Fusion"),
        make_patent("EP5", ["ACME"], ["B29C64/153"], date(2022, 4, 30), "Ceramic Printing"),
    ]


def make_embeddings_2d(n: int) -> np.ndarray:
    rng = np.random.RandomState(0)
    return rng.randn(n, 2).astype(np.float32)


def make_labels(n: int) -> np.ndarray:
    # Assign alternating clusters 0 and 1, last point is noise
    labels = np.array([i % 2 for i in range(n)])
    labels[-1] = -1
    return labels


def make_cluster_labels() -> dict[int, dict]:
    return {
        0: {"cpc_group": "B29C64", "cpc_label": "Additive Mfg", "keywords": ["binder", "jetting"], "display_label": "Binder Jetting (B29C64)"},
        1: {"cpc_group": "B22F10", "cpc_label": "Metal Powder", "keywords": ["laser", "sintering"], "display_label": "Laser Sintering (B22F10)"},
    }


# ---------------------------------------------------------------------------
# semantic_scatter
# ---------------------------------------------------------------------------

def test_scatter_returns_figure():
    patents = make_semantic_patents()
    fig = semantic_scatter(patents, make_embeddings_2d(5), make_labels(5), make_cluster_labels())
    assert isinstance(fig, go.Figure)


def test_scatter_has_traces():
    patents = make_semantic_patents()
    fig = semantic_scatter(patents, make_embeddings_2d(5), make_labels(5), make_cluster_labels())
    assert len(fig.data) > 0


def test_scatter_color_by_cluster():
    patents = make_semantic_patents()
    fig = semantic_scatter(patents, make_embeddings_2d(5), make_labels(5), make_cluster_labels(), color_by="cluster")
    assert isinstance(fig, go.Figure)


def test_scatter_color_by_cpc_group():
    patents = make_semantic_patents()
    fig = semantic_scatter(patents, make_embeddings_2d(5), make_labels(5), make_cluster_labels(), color_by="cpc_group")
    assert isinstance(fig, go.Figure)


def test_scatter_color_by_assignee():
    patents = make_semantic_patents()
    fig = semantic_scatter(patents, make_embeddings_2d(5), make_labels(5), make_cluster_labels(), color_by="assignee")
    assert isinstance(fig, go.Figure)


def test_scatter_color_by_year():
    patents = make_semantic_patents()
    fig = semantic_scatter(patents, make_embeddings_2d(5), make_labels(5), make_cluster_labels(), color_by="year")
    assert isinstance(fig, go.Figure)


def test_scatter_noise_trace_added():
    patents = make_semantic_patents()
    labels = make_labels(5)  # last point is noise
    fig = semantic_scatter(patents, make_embeddings_2d(5), labels, make_cluster_labels())
    trace_names = [t.name for t in fig.data]
    assert "Unclustered" in trace_names


def test_scatter_empty_patents():
    fig = semantic_scatter([], np.zeros((0, 2)), np.array([]), {})
    assert isinstance(fig, go.Figure)
    assert any("No data" in a.text for a in fig.layout.annotations)


# ---------------------------------------------------------------------------
# cluster_summary_table
# ---------------------------------------------------------------------------

def test_cluster_table_returns_dataframe():
    patents = make_semantic_patents()
    labels = make_labels(5)
    df = cluster_summary_table(patents, labels, make_cluster_labels())
    assert isinstance(df, pd.DataFrame)


def test_cluster_table_row_count_includes_noise():
    patents = make_semantic_patents()
    labels = make_labels(5)  # 2 clusters + noise
    df = cluster_summary_table(patents, labels, make_cluster_labels())
    # 2 real clusters + 1 noise row
    assert len(df) == 3


def test_cluster_table_row_count_no_noise():
    patents = make_semantic_patents()
    labels = np.array([0, 0, 1, 1, 0])  # no noise
    df = cluster_summary_table(patents, labels, make_cluster_labels())
    assert len(df) == 2


def test_cluster_table_has_required_columns():
    patents = make_semantic_patents()
    df = cluster_summary_table(patents, make_labels(5), make_cluster_labels())
    for col in ["Cluster", "Label", "Patents", "Top Assignees", "Keywords"]:
        assert col in df.columns


def test_cluster_table_patent_counts_sum_to_total():
    patents = make_semantic_patents()
    labels = make_labels(5)
    df = cluster_summary_table(patents, labels, make_cluster_labels())
    assert df["Patents"].sum() == len(patents)


def test_cluster_table_all_noise():
    patents = make_semantic_patents()
    labels = np.full(5, -1)
    df = cluster_summary_table(patents, labels, {})
    assert len(df) == 1
    assert df.iloc[0]["Cluster"] == -1


# ---------------------------------------------------------------------------
# detect_cross_domain
# ---------------------------------------------------------------------------

def test_crossdomain_returns_dataframe():
    patents = make_semantic_patents()
    labels = make_labels(5)
    df = detect_cross_domain(patents, labels, make_cluster_labels())
    assert isinstance(df, pd.DataFrame)


def test_crossdomain_empty_when_all_match():
    # All patents have B29C64, cluster 0 dominant CPC is also B29C64
    patents = [make_patent(f"EP{i}", ["ACME"], ["B29C64/153"], date(2020, 1, 1)) for i in range(4)]
    labels = np.array([0, 0, 0, 0])
    cluster_labels = {0: {"cpc_group": "B29C64", "display_label": "Binder Jetting"}}
    df = detect_cross_domain(patents, labels, cluster_labels)
    assert df.empty


def test_crossdomain_flags_mismatched_patent():
    # Patent with B22F10 but placed in cluster whose dominant CPC is B29C64
    patents = [
        make_patent("EP1", ["ACME"], ["B29C64/153"], date(2020, 1, 1)),
        make_patent("EP2", ["ACME"], ["B29C64/153"], date(2020, 1, 1)),
        make_patent("EP3", ["ODDONE"], ["B22F10/14"], date(2020, 1, 1)),  # misfit
    ]
    labels = np.array([0, 0, 0])
    cluster_labels = {0: {"cpc_group": "B29C64", "display_label": "Binder Jetting (B29C64)"}}
    df = detect_cross_domain(patents, labels, cluster_labels)
    assert len(df) == 1
    assert df.iloc[0]["patent_id"] == "EP3"
    assert df.iloc[0]["patent_cpc"] == "B22F10"
    assert df.iloc[0]["cluster_cpc"] == "B29C64"


def test_crossdomain_skips_noise_patents():
    patents = [
        make_patent("EP1", ["ACME"], ["B29C64/153"], date(2020, 1, 1)),
        make_patent("EP2", ["ACME"], ["B22F10/14"], date(2020, 1, 1)),  # noise
    ]
    labels = np.array([0, -1])
    cluster_labels = {0: {"cpc_group": "B29C64", "display_label": "Binder Jetting"}}
    df = detect_cross_domain(patents, labels, cluster_labels)
    assert df.empty  # noise patent skipped, EP1 matches its cluster


def test_crossdomain_has_required_columns():
    patents = make_semantic_patents()
    df = detect_cross_domain(patents, make_labels(5), make_cluster_labels())
    if not df.empty:
        for col in ["patent_id", "title", "assignee", "patent_cpc", "cluster_cpc", "explanation"]:
            assert col in df.columns
