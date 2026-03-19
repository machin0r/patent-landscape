import hashlib
import numpy as np
from pathlib import Path
from src.api.models import PatentRecord
from src.semantic.clean import build_embedding_text

CACHE_DIR = Path(__file__).parent.parent.parent / "cache"
MODEL_NAME = "all-MiniLM-L6-v2"


def _cache_path(query_hash: str) -> Path:
    """Path for cached embeddings. Keyed by the same hash used in query cache."""
    return CACHE_DIR / f"embeddings_{query_hash}.npy"


def _texts_hash(texts: list[str]) -> str:
    """
    Deterministic hash of the input texts.
    Used to detect when the underlying data has changed and embeddings need recomputing.
    """
    combined = "\n".join(texts)
    return hashlib.sha256(combined.encode()).hexdigest()[:16]


def embed_patents(
    patents: list[PatentRecord],
    cache_key: str | None = None,
) -> np.ndarray:
    """
    Embed patent title+abstract using sentence transformer.
    Returns numpy array of shape (n_patents, 384).
    Caches to disk. If cache_key is provided, uses it; otherwise hashes the texts.

    Patents with empty text get a zero vector (handled downstream as noise).
    """
    texts = [build_embedding_text(p.title, p.abstract) for p in patents]

    # Determine cache path
    key = cache_key or _texts_hash(texts)
    cache_file = _cache_path(key)

    if cache_file.exists():
        embeddings = np.load(cache_file)
        if embeddings.shape[0] == len(texts):
            return embeddings
        # Shape mismatch means data changed — recompute

    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(MODEL_NAME)

    # Handle empty texts: encode non-empty, insert zeros for empty
    non_empty_indices = [i for i, t in enumerate(texts) if t.strip()]
    non_empty_texts = [texts[i] for i in non_empty_indices]

    if non_empty_texts:
        non_empty_embeddings = model.encode(
            non_empty_texts,
            batch_size=32,
            show_progress_bar=True,
            normalize_embeddings=True,
        )
    else:
        return np.zeros((len(texts), 384), dtype=np.float32)

    # Build full array with zeros for empty texts
    dim = non_empty_embeddings.shape[1]
    embeddings = np.zeros((len(texts), dim), dtype=np.float32)
    for idx, emb in zip(non_empty_indices, non_empty_embeddings):
        embeddings[idx] = emb

    # Cache
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    np.save(cache_file, embeddings)

    return embeddings
