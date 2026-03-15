import numpy as np
import umap


def reduce_for_clustering(
    embeddings: np.ndarray,
    n_components: int = 50,
    n_neighbors: int = 15,
    min_dist: float = 0.0,
    random_state: int = 42,
) -> np.ndarray:
    """
    Reduce 384D embeddings to 50D for HDBSCAN clustering.
    min_dist=0.0 packs clusters tightly, which is what HDBSCAN wants.
    Returns array of shape (n_patents, n_components).
    """
    n = embeddings.shape[0]
    # UMAP requires n_components < n_samples and n_neighbors < n_samples,
    # and spectral init needs n > n_components + 1.
    effective_neighbors = min(n_neighbors, n - 1)
    effective_components = min(n_components, n - 2)  # keep n > n_components + 1

    if effective_neighbors < 2 or effective_components < 1:
        # Too few patents for UMAP — return as-is or truncated
        return embeddings[:, :n_components] if embeddings.shape[1] > n_components else embeddings

    reducer = umap.UMAP(
        n_components=effective_components,
        n_neighbors=effective_neighbors,
        min_dist=min_dist,
        metric="cosine",
        random_state=random_state,
    )
    return reducer.fit_transform(embeddings)


def reduce_for_visualisation(
    embeddings: np.ndarray,
    n_neighbors: int = 15,
    min_dist: float = 0.1,
    random_state: int = 42,
) -> np.ndarray:
    """
    Reduce 384D embeddings to 2D for scatter plot.
    min_dist=0.1 gives some spread for readability.
    Returns array of shape (n_patents, 2).
    """
    n = embeddings.shape[0]
    effective_neighbors = min(n_neighbors, n - 1)
    # Spectral init needs n > n_components + 1 = 3, so n >= 4 for 2D
    if effective_neighbors < 2 or n < 4:
        # Fallback: random 2D positions
        rng = np.random.RandomState(random_state)
        return rng.randn(embeddings.shape[0], 2).astype(np.float32)

    reducer = umap.UMAP(
        n_components=2,
        n_neighbors=effective_neighbors,
        min_dist=min_dist,
        metric="cosine",
        random_state=random_state,
    )
    return reducer.fit_transform(embeddings)
