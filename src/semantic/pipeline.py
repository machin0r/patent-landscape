import numpy as np
from pathlib import Path
from src.api.models import PatentRecord
from src.semantic.embed import embed_patents
from src.semantic.reduce import reduce_for_clustering, reduce_for_visualisation
from src.semantic.cluster import cluster_patents, cluster_summary_stats
from src.semantic.label import label_all_clusters

CACHE_DIR = Path(__file__).parent.parent.parent / "cache"


class SemanticResult:
    """Container for all semantic analysis outputs."""

    def __init__(
        self,
        embeddings: np.ndarray,
        embeddings_2d: np.ndarray,
        labels: np.ndarray,
        cluster_labels: dict[int, dict],
        stats: dict,
    ):
        self.embeddings = embeddings
        self.embeddings_2d = embeddings_2d
        self.labels = labels
        self.cluster_labels = cluster_labels
        self.stats = stats

    @property
    def n_clusters(self) -> int:
        return self.stats["n_clusters"]

    @property
    def n_noise(self) -> int:
        return self.stats["n_noise"]

    def to_dict(self) -> dict:
        """Serialize to JSON-compatible dict."""
        return {
            "embeddings": self.embeddings.tolist(),
            "embeddings_2d": self.embeddings_2d.tolist(),
            "labels": self.labels.tolist(),
            "cluster_labels": {str(k): v for k, v in self.cluster_labels.items()},
            "stats": self.stats,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SemanticResult":
        """Reconstruct from JSON-compatible dict."""
        return cls(
            embeddings=np.array(data["embeddings"], dtype=np.float32),
            embeddings_2d=np.array(data["embeddings_2d"], dtype=np.float32),
            labels=np.array(data["labels"], dtype=np.int64),
            cluster_labels={int(k): v for k, v in data["cluster_labels"].items()},
            stats=data["stats"],
        )


def run_semantic_pipeline(
    patents: list[PatentRecord],
    cache_key: str | None = None,
    min_cluster_size: int = 5,
    min_samples: int = 3,
    cpc_labels: dict[str, str] | None = None,
) -> SemanticResult:
    """
    Full semantic pipeline: embed → reduce → cluster → label.

    Caches embeddings. UMAP and HDBSCAN are fast enough to rerun
    (lets the user tweak clustering params without cache invalidation issues).

    Returns SemanticResult with everything the viz layer needs.
    """
    # Step 1: Embed (cached)
    embeddings = embed_patents(patents, cache_key=cache_key)

    # Step 2: Reduce
    embeddings_50d = reduce_for_clustering(embeddings)
    embeddings_2d = reduce_for_visualisation(embeddings)

    # Step 3: Cluster
    labels = cluster_patents(
        embeddings_50d,
        min_cluster_size=min_cluster_size,
        min_samples=min_samples,
    )
    stats = cluster_summary_stats(labels)

    # Step 4: Label
    cluster_labels = label_all_clusters(patents, labels, cpc_labels=cpc_labels)

    return SemanticResult(
        embeddings=embeddings,
        embeddings_2d=embeddings_2d,
        labels=labels,
        cluster_labels=cluster_labels,
        stats=stats,
    )
