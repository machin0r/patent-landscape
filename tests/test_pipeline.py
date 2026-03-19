import numpy as np
import pytest
from datetime import date
from unittest.mock import patch
from src.api.models import PatentRecord
from src.semantic.pipeline import run_semantic_pipeline, SemanticResult


def make_patent(patent_id: str, title: str, abstract: str = "", cpc: str = "B29C64/153") -> PatentRecord:
    return PatentRecord(
        patent_id=patent_id,
        title=title,
        abstract=abstract,
        cpc_codes=[cpc],
        assignees=["Test Corp"],
        filing_date=date(2020, 1, 1),
    )


def make_patents(n: int) -> list[PatentRecord]:
    return [make_patent(f"EP{i:03d}", f"Patent Title {i}", f"Abstract text for patent {i}.") for i in range(n)]


def fake_embed(patents, cache_key=None):
    """Return random normalised vectors without hitting disk or model."""
    rng = np.random.RandomState(42)
    n = len(patents)
    vecs = rng.randn(n, 384).astype(np.float32)
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    return vecs / norms


@pytest.fixture
def patents_50():
    return make_patents(50)


@patch("src.semantic.pipeline.embed_patents", side_effect=fake_embed)
def test_pipeline_returns_semantic_result(mock_embed, patents_50):
    result = run_semantic_pipeline(patents_50)
    assert isinstance(result, SemanticResult)


@patch("src.semantic.pipeline.embed_patents", side_effect=fake_embed)
def test_pipeline_embeddings_2d_shape(mock_embed, patents_50):
    result = run_semantic_pipeline(patents_50)
    assert result.embeddings_2d.shape == (50, 2)


@patch("src.semantic.pipeline.embed_patents", side_effect=fake_embed)
def test_pipeline_labels_length(mock_embed, patents_50):
    result = run_semantic_pipeline(patents_50)
    assert len(result.labels) == 50


@patch("src.semantic.pipeline.embed_patents", side_effect=fake_embed)
def test_pipeline_embeddings_shape(mock_embed, patents_50):
    result = run_semantic_pipeline(patents_50)
    assert result.embeddings.shape == (50, 384)


@patch("src.semantic.pipeline.embed_patents", side_effect=fake_embed)
def test_pipeline_cluster_labels_keys_are_non_noise(mock_embed, patents_50):
    result = run_semantic_pipeline(patents_50)
    for cluster_id in result.cluster_labels:
        assert cluster_id != -1
        assert cluster_id >= 0


@patch("src.semantic.pipeline.embed_patents", side_effect=fake_embed)
def test_pipeline_stats_populated(mock_embed, patents_50):
    result = run_semantic_pipeline(patents_50)
    assert "n_clusters" in result.stats
    assert "n_noise" in result.stats
    assert "n_total" in result.stats
    assert result.stats["n_total"] == 50


@patch("src.semantic.pipeline.embed_patents", side_effect=fake_embed)
def test_pipeline_n_clusters_property(mock_embed, patents_50):
    result = run_semantic_pipeline(patents_50)
    assert result.n_clusters == result.stats["n_clusters"]


@patch("src.semantic.pipeline.embed_patents", side_effect=fake_embed)
def test_pipeline_n_noise_property(mock_embed, patents_50):
    result = run_semantic_pipeline(patents_50)
    assert result.n_noise == result.stats["n_noise"]


@patch("src.semantic.pipeline.embed_patents", side_effect=fake_embed)
def test_pipeline_cluster_labels_have_required_fields(mock_embed, patents_50):
    result = run_semantic_pipeline(patents_50)
    for cluster_id, info in result.cluster_labels.items():
        assert "cpc_group" in info
        assert "keywords" in info
        assert "display_label" in info


@patch("src.semantic.pipeline.embed_patents", side_effect=fake_embed)
def test_pipeline_noise_plus_clustered_equals_total(mock_embed, patents_50):
    result = run_semantic_pipeline(patents_50)
    clustered = sum(result.stats["cluster_sizes"].values())
    assert clustered + result.n_noise == 50


@patch("src.semantic.pipeline.embed_patents", side_effect=fake_embed)
def test_pipeline_passes_cache_key_to_embed(mock_embed, patents_50):
    run_semantic_pipeline(patents_50, cache_key="my_key")
    mock_embed.assert_called_once_with(patents_50, cache_key="my_key")
