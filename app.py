import os
import pandas as pd
import streamlit as st

from src.api.models import SearchQuery
from src.clustering.cpc import CPC_SECTIONS, truncate_to_group
from src.clustering.matrix import assignee_summary
from src.pipeline.fetch import fetch_patents_sync, patents_to_dataframe
from src.presets import PRESETS, load_preset_result
from src.viz.bubbles import assignee_bubble_chart
from src.viz.timeline import filing_timeline
from src.viz.tree import technology_tree
from src.viz.whitespace import whitespace_map
from src.semantic.pipeline import run_semantic_pipeline
from src.viz.scatter import semantic_scatter
from src.viz.cluster_table import cluster_summary_table
from src.viz.crossdomain import detect_cross_domain

try:
    from src.api.epo_client import EPOSettings
    EPOSettings()          # raises ValidationError if keys are missing
    HAS_CREDENTIALS = True
except Exception:
    HAS_CREDENTIALS = False

st.set_page_config(page_title="Patent Landscape Visualiser", layout="wide")
st.title("Patent Landscape Visualiser")

# ---------------------------------------------------------------------------
# Sidebar — query input
# ---------------------------------------------------------------------------
with st.sidebar:
    if HAS_CREDENTIALS:
        st.header("Search Parameters")
        query = st.text_input("Technology keyword", value="binder jetting")
        cpc_code = st.text_input("CPC code filter (optional)", placeholder="e.g. B29C")
        col1, col2 = st.columns(2)
        today = pd.Timestamp.today().normalize()
        with col1:
            date_from = st.date_input("From", value=pd.Timestamp("2010-01-01"),
                                      min_value=pd.Timestamp("1950-01-01"),
                                      max_value=today)
        with col2:
            date_to = st.date_input("To", value=today,
                                    min_value=pd.Timestamp("1950-01-01"),
                                    max_value=today)
        max_results = st.slider("Max patents", 50, 2000, 100, step=50)
        if max_results > 500:
            st.warning("Fetching over 500 patents can take several minutes due to EPO API rate limits.")
        run_search = st.button("Search", type="primary", use_container_width=True)

        st.divider()
        st.subheader("Clustering")
        min_cluster_size_param = st.slider("Min cluster size", 2, 20, 5)
        st.caption("Results are cached for 7 days. Clear the `cache/` folder to force a fresh fetch.")
    else:
        st.header("Patent Landscapes")
        st.caption("Select a pre-computed landscape to explore. Add EPO credentials to unlock live search.")
        selected_preset = st.selectbox("Select a patent landscape", list(PRESETS.keys()))
        st.divider()
        st.subheader("Clustering")
        min_cluster_size_param = st.slider("Min cluster size", 2, 20, 5)

# ---------------------------------------------------------------------------
# Session state — persist results across tab switches
# ---------------------------------------------------------------------------
if "result" not in st.session_state:
    st.session_state.result = None
if "semantic" not in st.session_state:
    st.session_state.semantic = None
if "selected_groups" not in st.session_state:
    st.session_state.selected_groups = []
if "selected_countries" not in st.session_state:
    st.session_state.selected_countries = []
if "last_preset" not in st.session_state:
    st.session_state.last_preset = None
if "selected_cluster" not in st.session_state:
    st.session_state.selected_cluster = None

# ---------------------------------------------------------------------------
# Run search / load preset
# ---------------------------------------------------------------------------
if HAS_CREDENTIALS:
    if run_search:
        if not query.strip():
            st.sidebar.error("Please enter a keyword.")
        else:
            search_query = SearchQuery(
                query=query.strip(),
                cpc_code=cpc_code.strip() or None,
                date_from=str(date_from),
                date_to=str(date_to),
                max_results=max_results,
            )
            try:
                with st.spinner(f"Fetching patents for '{query}'…"):
                    result = fetch_patents_sync(search_query)
                st.session_state.result = result
                st.session_state.semantic = None  # clear so pipeline reruns
                st.session_state.selected_cluster = None
                # Reset filters on new search
                all_groups = sorted({
                    truncate_to_group(c)
                    for p in result.patents
                    for c in p.cpc_codes
                })
                st.session_state.selected_groups = all_groups
                st.session_state.selected_countries = sorted({
                    p.patent_id[:2] for p in result.patents if p.patent_id
                })
            except Exception as exc:
                msg = str(exc)
                if "401" in msg or "credentials" in msg.lower():
                    st.error("Authentication failed — check your EPO credentials in `.env`.")
                elif "403" in msg:
                    st.error("EPO rate limit hit. Wait a minute and try again.")
                elif "404" in msg:
                    st.warning("No results found. Try broader keywords or a wider date range.")
                else:
                    st.error(f"Unexpected error: {exc}")
else:
    if st.session_state.last_preset != selected_preset:
        st.session_state.last_preset = selected_preset
        result = load_preset_result(selected_preset)
        st.session_state.result = result
        st.session_state.semantic = None  # clear so pipeline reruns
        st.session_state.selected_cluster = None
        st.session_state.selected_groups = sorted({
            truncate_to_group(c)
            for p in result.patents
            for c in p.cpc_codes
        })
        st.session_state.selected_countries = sorted({
            p.patent_id[:2] for p in result.patents if p.patent_id
        })

# ---------------------------------------------------------------------------
# Display results
# ---------------------------------------------------------------------------
result = st.session_state.result

if result is None:
    st.info("Enter a keyword in the sidebar and press **Search** to get started.")
    st.stop()

if not result.patents:
    st.warning("No patents found. Try different keywords or a wider date range.")
    st.stop()

st.success(f"Found **{result.fetched_count}** patents for *{result.query.query}*")

# ---------------------------------------------------------------------------
# Filters (cross-view, stored in session state)
# ---------------------------------------------------------------------------
with st.expander("Filters", expanded=True):
    filter_col1, filter_col2, filter_col3 = st.columns([1, 2, 2])
    with filter_col1:
        min_patents = st.slider("Min patents per assignee", 1, 20, 1)
    with filter_col2:
        all_groups = sorted({
            truncate_to_group(c)
            for p in result.patents
            for c in p.cpc_codes
        })
        selected_groups = st.multiselect(
            "CPC groups",
            options=all_groups,
            default=st.session_state.selected_groups or all_groups,
            key="group_filter",
        )
        st.session_state.selected_groups = selected_groups
    with filter_col3:
        all_countries = sorted({p.patent_id[:2] for p in result.patents if p.patent_id})
        selected_countries = st.multiselect(
            "Publication country",
            options=all_countries,
            default=st.session_state.selected_countries or all_countries,
            key="country_filter",
            help="Filter by the country/office where the patent was published (e.g. US, EP, WO, DE)",
        )
        st.session_state.selected_countries = selected_countries

# Apply filters
filtered_patents = result.patents
if selected_groups:
    filtered_patents = [
        p for p in filtered_patents
        if not p.cpc_codes or any(truncate_to_group(c) in selected_groups for c in p.cpc_codes)
    ]
if selected_countries:
    filtered_patents = [
        p for p in filtered_patents
        if p.patent_id and p.patent_id[:2] in selected_countries
    ]

# ---------------------------------------------------------------------------
# Semantic pipeline — runs once per result, cached in session state
# ---------------------------------------------------------------------------
if len(result.patents) < 10:
    st.info("Semantic analysis requires at least 10 patents. Broaden your search to enable this feature.")
    semantic = None
elif st.session_state.semantic is None:
    with st.spinner("Running semantic analysis (first run may take ~30s to download model)…"):
        st.session_state.semantic = run_semantic_pipeline(
            result.patents,
            cache_key=None,
            min_cluster_size=min_cluster_size_param,
            min_samples=3,
        )
    semantic = st.session_state.semantic
    st.success(
        f"Semantic analysis: {len(result.patents)} patents, "
        f"{semantic.n_clusters} clusters, {semantic.n_noise} unclustered"
    )
else:
    semantic = st.session_state.semantic

# ---------------------------------------------------------------------------
# Cluster filter — set in tab 6, propagated to all other views
# ---------------------------------------------------------------------------
selected_cluster = st.session_state.selected_cluster

if semantic is not None and selected_cluster is not None:
    cluster_patent_ids = {
        result.patents[i].patent_id
        for i, lbl in enumerate(semantic.labels)
        if lbl == selected_cluster
    }
    cluster_filtered_patents = [p for p in filtered_patents if p.patent_id in cluster_patent_ids]
    if not cluster_filtered_patents:
        cluster_filtered_patents = filtered_patents  # fallback if intersection is empty
else:
    cluster_filtered_patents = filtered_patents

df = patents_to_dataframe(cluster_filtered_patents)
summary = assignee_summary(cluster_filtered_patents)

# Banner when a cluster filter is active
if selected_cluster is not None and semantic is not None:
    cluster_display = semantic.cluster_labels.get(selected_cluster, {}).get(
        "display_label", f"Cluster {selected_cluster}"
    )
    st.info(
        f"Filtered to **Cluster {selected_cluster}: {cluster_display}** "
        f"— {len(cluster_filtered_patents)} patents. "
        f"Select **All** in the Cluster Summary tab to clear."
    )

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
    "Assignee Landscape",
    "Filing Timeline",
    "Technology Tree",
    "White Space Map",
    "Semantic Map",
    "Cluster Summary",
    "Cross-Domain",
    "Raw Data",
])

with tab1:
    st.subheader("Assignee Landscape")
    st.caption("Bubble size = patent count. Color = primary CPC group.")
    bubble_color = st.radio("Colour by", ["CPC Group", "Semantic Cluster"], horizontal=True, key="bubble_color")
    fig = assignee_bubble_chart(summary, min_patents=min_patents)
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Patent Filing Timeline")
    top_n = st.slider("Top N CPC groups", 3, 20, 10, key="timeline_top_n")
    if semantic is not None and selected_cluster is None:
        # Only show the per-tab cluster filter when no global filter is active
        cluster_options = ["All"] + [
            f"Cluster {k}: {v['display_label']}" for k, v in semantic.cluster_labels.items()
        ]
        selected_cluster_label = st.selectbox("Filter by semantic cluster", cluster_options, key="timeline_cluster")
        if selected_cluster_label != "All":
            cluster_id = int(selected_cluster_label.split(":")[0].replace("Cluster", "").strip())
            cluster_patent_ids_local = {
                result.patents[i].patent_id
                for i, lbl in enumerate(semantic.labels)
                if lbl == cluster_id
            }
            timeline_patents = [p for p in cluster_filtered_patents if p.patent_id in cluster_patent_ids_local]
            timeline_df = patents_to_dataframe(timeline_patents)
        else:
            timeline_df = df
    else:
        timeline_df = df
    fig = filing_timeline(timeline_df, top_n_groups=top_n)
    st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.subheader("Technology Classification Tree")
    sections_present = sorted({c[0] for p in cluster_filtered_patents for c in p.cpc_codes})
    section_options = ["All"] + [f"{s} – {CPC_SECTIONS.get(s, s)}" for s in sections_present]
    selected_label = st.selectbox("Filter by section", section_options, key="tree_section")
    selected_section = selected_label[0] if selected_label != "All" else None
    fig = technology_tree(cluster_filtered_patents, selected_section=selected_section)
    st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.subheader("White Space Map")
    st.caption("Green = sparse (opportunity), Yellow = moderate, Red = crowded.")
    density_level = st.radio(
        "Granularity", ["subclass", "group"], horizontal=True, key="ws_level"
    )
    fig = whitespace_map(cluster_filtered_patents, level=density_level)
    st.plotly_chart(fig, use_container_width=True)

with tab5:
    st.subheader("Semantic Map")
    if semantic is None:
        st.info("Semantic analysis not available. Ensure at least 10 patents are loaded.")
    else:
        color_mode = st.radio(
            "Colour by",
            ["cluster", "cpc_group", "assignee", "year"],
            horizontal=True,
            key="scatter_color",
        )
        # Slice embeddings/labels to match the filtered patent set
        filtered_ids = {p.patent_id for p in cluster_filtered_patents}
        scatter_indices = [i for i, p in enumerate(result.patents) if p.patent_id in filtered_ids]
        scatter_patents = [result.patents[i] for i in scatter_indices]
        scatter_embeddings_2d = semantic.embeddings_2d[scatter_indices]
        scatter_labels = semantic.labels[scatter_indices]

        fig = semantic_scatter(
            scatter_patents,
            scatter_embeddings_2d,
            scatter_labels,
            semantic.cluster_labels,
            color_by=color_mode,
        )
        st.plotly_chart(fig, use_container_width=True)

with tab6:
    st.subheader("Cluster Summary")
    if semantic is None:
        st.info("Semantic analysis not available. Ensure at least 10 patents are loaded.")
    else:
        st.selectbox(
            "Select cluster to filter all views",
            [None] + list(semantic.cluster_labels.keys()),
            format_func=lambda x: "All" if x is None else semantic.cluster_labels[x]["display_label"],
            key="selected_cluster",
        )
        summary_df = cluster_summary_table(result.patents, semantic.labels, semantic.cluster_labels)
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

with tab7:
    st.subheader("Cross-Domain Patents")
    if semantic is None:
        st.info("Semantic analysis not available. Ensure at least 10 patents are loaded.")
    else:
        crossdomain_df = detect_cross_domain(result.patents, semantic.labels, semantic.cluster_labels)
        if crossdomain_df.empty:
            st.info("No cross-domain patents detected. All patents match their cluster's CPC classification.")
        else:
            st.write(
                f"Found **{len(crossdomain_df)}** patents where semantic clustering disagrees "
                f"with CPC classification."
            )
            st.dataframe(crossdomain_df, use_container_width=True, hide_index=True)

with tab8:
    st.subheader("Raw Patent Data")

    # Country breakdown
    country_counts = {}
    for p in cluster_filtered_patents:
        cc = p.patent_id[:2] if p.patent_id else "??"
        country_counts[cc] = country_counts.get(cc, 0) + 1
    if country_counts:
        import plotly.express as px
        cc_df = pd.DataFrame(
            sorted(country_counts.items(), key=lambda x: -x[1]),
            columns=["Country", "Patents"]
        )
        st.caption(f"Country breakdown across {len(cluster_filtered_patents)} patents")
        st.plotly_chart(
            px.bar(cc_df, x="Country", y="Patents", title="Patents by Publication Country"),
            use_container_width=True,
        )

    display_cols = ["patent_id", "title", "filing_date", "assignees", "cpc_codes"]
    available_cols = [c for c in display_cols if c in df.columns]
    st.dataframe(df[available_cols], use_container_width=True, height=400)
    csv = df.to_csv(index=False).encode()
    st.download_button("Download CSV", csv, "patents.csv", "text/csv")
