import numpy as np
import pytest
from sklearn.datasets import make_blobs
from src.semantic.cluster import cluster_patents, cluster_summary_stats, get_noise_patents


def make_tight_blobs(n_per_cluster: int = 30, n_clusters: int = 3, n_features: int = 50, seed: int = 42):
    """Generate clearly separated blobs in 50D that HDBSCAN should find."""
    X, y = make_blobs(
        n_samples=n_per_cluster * n_clusters,
        n_features=n_features,
        centers=n_clusters,
        cluster_std=0.5,  # tight blobs
        random_state=seed,
    )
    return X.astype(np.float32), y


def test_cluster_finds_expected_clusters():
    X, _ = make_tight_blobs(n_per_cluster=30, n_clusters=3)
    labels = cluster_patents(X, min_cluster_size=5, min_samples=3)
    stats = cluster_summary_stats(labels)
    # Should find ~3 clusters (tight blobs, generous threshold)
    assert stats["n_clusters"] >= 2
    assert stats["n_clusters"] <= 5


def test_cluster_labels_length_matches_input():
    X, _ = make_tight_blobs()
    labels = cluster_patents(X)
    assert len(labels) == len(X)


def test_cluster_labels_are_integers():
    X, _ = make_tight_blobs()
    labels = cluster_patents(X)
    assert labels.dtype.kind == "i"


def test_noise_label_is_minus_one():
    X, _ = make_tight_blobs()
    labels = cluster_patents(X)
    # All labels are either -1 (noise) or >= 0 (cluster)
    assert np.all(labels >= -1)


def test_cluster_summary_stats_correct_counts():
    labels = np.array([0, 0, 0, 1, 1, 1, 2, 2, -1, -1])
    stats = cluster_summary_stats(labels)
    assert stats["n_clusters"] == 3
    assert stats["n_noise"] == 2
    assert stats["n_total"] == 10
    assert stats["cluster_sizes"] == {0: 3, 1: 3, 2: 2}


def test_cluster_summary_stats_all_noise():
    labels = np.array([-1, -1, -1])
    stats = cluster_summary_stats(labels)
    assert stats["n_clusters"] == 0
    assert stats["n_noise"] == 3
    assert stats["cluster_sizes"] == {}


def test_cluster_summary_stats_no_noise():
    labels = np.array([0, 0, 1, 1, 1])
    stats = cluster_summary_stats(labels)
    assert stats["n_noise"] == 0
    assert stats["n_clusters"] == 2


def test_get_noise_patents_returns_correct_indices():
    labels = np.array([0, -1, 1, -1, 0])
    noise = get_noise_patents(labels)
    assert noise == [1, 3]


def test_get_noise_patents_empty_when_no_noise():
    labels = np.array([0, 0, 1, 1])
    assert get_noise_patents(labels) == []


def test_cluster_very_few_points_no_crash():
    """5 points should not crash — min_cluster_size is adjusted down."""
    rng = np.random.RandomState(0)
    X = rng.randn(5, 50).astype(np.float32)
    labels = cluster_patents(X)
    assert len(labels) == 5


def test_cluster_adjusts_min_cluster_size_for_small_datasets():
    """With 10 points, effective_min_cluster = max(2, 10//5) = 2, not the default 5."""
    rng = np.random.RandomState(0)
    X = rng.randn(10, 50).astype(np.float32)
    # Should not crash regardless of default min_cluster_size
    labels = cluster_patents(X, min_cluster_size=5)
    assert len(labels) == 10
