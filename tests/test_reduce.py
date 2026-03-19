import numpy as np
import pytest
from src.semantic.reduce import reduce_for_clustering, reduce_for_visualisation


def make_embeddings(n: int, dim: int = 384, seed: int = 0) -> np.ndarray:
    rng = np.random.RandomState(seed)
    vecs = rng.randn(n, dim).astype(np.float32)
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    return vecs / norms


def test_reduce_clustering_output_shape():
    # Need > 50 samples so n_components=50 is valid (UMAP requires n_components < n_samples)
    embeddings = make_embeddings(100)
    result = reduce_for_clustering(embeddings)
    assert result.shape == (100, 50)


def test_reduce_visualisation_output_shape():
    embeddings = make_embeddings(50)
    result = reduce_for_visualisation(embeddings)
    assert result.shape == (50, 2)


def test_reduce_clustering_deterministic():
    embeddings = make_embeddings(100)
    r1 = reduce_for_clustering(embeddings, random_state=42)
    r2 = reduce_for_clustering(embeddings, random_state=42)
    np.testing.assert_array_equal(r1, r2)


def test_reduce_visualisation_deterministic():
    embeddings = make_embeddings(100)
    r1 = reduce_for_visualisation(embeddings, random_state=42)
    r2 = reduce_for_visualisation(embeddings, random_state=42)
    np.testing.assert_array_equal(r1, r2)


def test_reduce_clustering_few_points_no_crash():
    """With only 3 vectors, falls back to passthrough (n > n_components+1 not satisfiable)."""
    embeddings = make_embeddings(3)
    result = reduce_for_clustering(embeddings)
    assert result.shape[0] == 3  # row count preserved


def test_reduce_visualisation_few_points_no_crash():
    """With only 3 vectors, falls back to random 2D positions."""
    embeddings = make_embeddings(3)
    result = reduce_for_visualisation(embeddings)
    assert result.shape == (3, 2)


def test_reduce_visualisation_single_point_fallback():
    """Single point: effective_neighbors < 2, falls back to random positions."""
    embeddings = make_embeddings(1)
    result = reduce_for_visualisation(embeddings)
    assert result.shape == (1, 2)


def test_reduce_clustering_single_point_fallback():
    embeddings = make_embeddings(1)
    result = reduce_for_clustering(embeddings)
    assert result.shape[0] == 1


def test_reduce_clustering_custom_n_components():
    embeddings = make_embeddings(50)
    result = reduce_for_clustering(embeddings, n_components=10)
    assert result.shape == (50, 10)  # 10 < 50 so no clamping needed


def test_reduce_visualisation_fallback_is_deterministic():
    """Fallback path (< 2 effective neighbors) should be seeded."""
    embeddings = make_embeddings(1)
    r1 = reduce_for_visualisation(embeddings, random_state=42)
    r2 = reduce_for_visualisation(embeddings, random_state=42)
    np.testing.assert_array_equal(r1, r2)
