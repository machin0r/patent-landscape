import numpy as np
import hdbscan


def cluster_patents(
    embeddings_50d: np.ndarray,
    min_cluster_size: int = 5,
    min_samples: int = 3,
) -> np.ndarray:
    """
    Cluster the 50D UMAP embeddings using HDBSCAN.
    Returns integer array of cluster labels. -1 = noise (unclustered).

    Adjusts min_cluster_size downward if the dataset is small.
    """
    n = embeddings_50d.shape[0]

    # Adjust for small datasets
    effective_min_cluster = min(min_cluster_size, max(2, n // 5))
    effective_min_samples = min(min_samples, effective_min_cluster)

    clusterer = hdbscan.HDBSCAN(
        min_cluster_size=effective_min_cluster,
        min_samples=effective_min_samples,
        metric="euclidean",
        cluster_selection_method="eom",
    )
    labels = clusterer.fit_predict(embeddings_50d)
    return labels


def cluster_summary_stats(labels: np.ndarray) -> dict:
    """
    Quick summary for logging/display.
    Returns dict with n_clusters, n_noise, cluster_sizes.
    """
    unique_labels = set(labels)
    n_clusters = len(unique_labels - {-1})
    n_noise = int(np.sum(labels == -1))
    cluster_sizes = {}
    for label in sorted(unique_labels - {-1}):
        cluster_sizes[int(label)] = int(np.sum(labels == label))

    return {
        "n_clusters": n_clusters,
        "n_noise": n_noise,
        "n_total": len(labels),
        "cluster_sizes": cluster_sizes,
    }


def get_noise_patents(labels: np.ndarray) -> list[int]:
    """Return indices of patents labelled as noise (-1)."""
    return [int(i) for i, l in enumerate(labels) if l == -1]
