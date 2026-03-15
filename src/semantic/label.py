from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np
from src.api.models import PatentRecord
from src.clustering.cpc import truncate_to_group


def get_cluster_top_cpc(
    patents: list[PatentRecord],
    labels: np.ndarray,
    cluster_id: int,
) -> str | None:
    """
    Most common CPC group among patents in this cluster.
    Returns group code string or None if cluster is empty.
    """
    group_counter: Counter = Counter()
    for i, label in enumerate(labels):
        if label == cluster_id:
            for code in patents[i].cpc_codes:
                group_counter[truncate_to_group(code)] += 1

    if not group_counter:
        return None
    return group_counter.most_common(1)[0][0]


def get_cluster_keywords(
    cluster_abstracts: list[str],
    all_abstracts: list[str],
    n: int = 5,
) -> list[str]:
    """
    Top TF-IDF terms for a cluster relative to the full corpus.
    Uses bigrams to capture phrases like 'powder bed' and 'binder jetting'.
    Returns list of up to n keyword strings.
    """
    if not cluster_abstracts or not all_abstracts:
        return []

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=1000,
        min_df=1,
    )

    try:
        vectorizer.fit(all_abstracts)
    except ValueError:
        return []

    cluster_matrix = vectorizer.transform(cluster_abstracts)
    mean_tfidf = np.asarray(cluster_matrix.mean(axis=0)).flatten()

    feature_names = vectorizer.get_feature_names_out()
    top_indices = mean_tfidf.argsort()[::-1][:n]

    return [feature_names[i] for i in top_indices if mean_tfidf[i] > 0]


def label_all_clusters(
    patents: list[PatentRecord],
    labels: np.ndarray,
    cpc_labels: dict[str, str] | None = None,
) -> dict[int, dict]:
    """
    Build label for every cluster.
    Returns dict keyed by cluster_id:
    {
        0: {
            "cpc_group": "B29C64",
            "cpc_label": "Additive Manufacturing",
            "keywords": ["powder bed", "laser sintering", "thermal control", ...],
            "display_label": "Powder Bed Fusion (B29C64)",
        },
        ...
    }
    """
    from src.semantic.clean import build_embedding_text

    unique_clusters = sorted(set(labels) - {-1})
    all_texts = [build_embedding_text(p.title, p.abstract) for p in patents]

    result = {}
    for cluster_id in unique_clusters:
        cluster_indices = [i for i, l in enumerate(labels) if l == cluster_id]
        cluster_texts = [all_texts[i] for i in cluster_indices]

        top_cpc = get_cluster_top_cpc(patents, labels, cluster_id)
        keywords = get_cluster_keywords(cluster_texts, all_texts, n=5)

        keyword_part = ", ".join(keywords[:3]) if keywords else "Unknown"
        cpc_part = ""
        if top_cpc:
            readable = (cpc_labels or {}).get(top_cpc, top_cpc)
            cpc_part = f" ({readable})"

        result[cluster_id] = {
            "cpc_group": top_cpc,
            "cpc_label": (cpc_labels or {}).get(top_cpc, top_cpc) if top_cpc else None,
            "keywords": keywords,
            "display_label": f"{keyword_part}{cpc_part}",
        }

    return result
