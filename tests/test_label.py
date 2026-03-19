import numpy as np
import pytest
from datetime import date
from src.api.models import PatentRecord
from src.semantic.label import get_cluster_top_cpc, get_cluster_keywords, label_all_clusters


def make_patent(patent_id: str, title: str, abstract: str, cpc_codes: list[str]) -> PatentRecord:
    return PatentRecord(
        patent_id=patent_id,
        title=title,
        abstract=abstract,
        cpc_codes=cpc_codes,
        assignees=["Test Corp"],
        filing_date=date(2020, 1, 1),
    )


# 5 laser/sintering patents in cluster 0, 5 binder/ceramic patents in cluster 1
LASER_PATENTS = [
    make_patent(f"EP10{i}", f"Laser Sintering Method {i}",
                f"A laser sintering process uses powder metal particles at high temperature with laser energy.",
                ["B22F10/28"])
    for i in range(5)
]

BINDER_PATENTS = [
    make_patent(f"EP20{i}", f"Binder Jetting Ceramic {i}",
                f"Binder jetting deposits ceramic binder material layer by layer to form ceramic parts.",
                ["B29C64/112"])
    for i in range(5)
]

ALL_PATENTS = LASER_PATENTS + BINDER_PATENTS
LABELS = np.array([0, 0, 0, 0, 0, 1, 1, 1, 1, 1])


def test_get_cluster_top_cpc_cluster_0():
    top = get_cluster_top_cpc(ALL_PATENTS, LABELS, cluster_id=0)
    assert top == "B22F10"  # truncate_to_group("B22F10/28") = "B22F10"


def test_get_cluster_top_cpc_cluster_1():
    top = get_cluster_top_cpc(ALL_PATENTS, LABELS, cluster_id=1)
    assert top == "B29C64"  # truncate_to_group("B29C64/112") = "B29C64"


def test_get_cluster_top_cpc_empty_cluster():
    result = get_cluster_top_cpc(ALL_PATENTS, LABELS, cluster_id=99)
    assert result is None


def test_get_cluster_top_cpc_no_cpc_codes():
    patents = [make_patent("EP999", "No CPC", "some text", [])]
    labels = np.array([0])
    result = get_cluster_top_cpc(patents, labels, cluster_id=0)
    assert result is None


def test_get_cluster_keywords_cluster_0_contains_laser_terms():
    all_texts = [p.abstract for p in ALL_PATENTS]
    cluster_texts = [p.abstract for p in LASER_PATENTS]
    keywords = get_cluster_keywords(cluster_texts, all_texts, n=5)
    assert len(keywords) > 0
    combined = " ".join(keywords).lower()
    assert any(term in combined for term in ["laser", "sintering", "powder", "metal"])


def test_get_cluster_keywords_cluster_1_contains_binder_terms():
    all_texts = [p.abstract for p in ALL_PATENTS]
    cluster_texts = [p.abstract for p in BINDER_PATENTS]
    keywords = get_cluster_keywords(cluster_texts, all_texts, n=5)
    assert len(keywords) > 0
    combined = " ".join(keywords).lower()
    assert any(term in combined for term in ["binder", "jetting", "ceramic"])


def test_get_cluster_keywords_empty_cluster_abstracts():
    result = get_cluster_keywords([], ["some text"])
    assert result == []


def test_get_cluster_keywords_empty_corpus():
    result = get_cluster_keywords(["some text"], [])
    assert result == []


def test_label_all_clusters_returns_entries_for_both_clusters():
    result = label_all_clusters(ALL_PATENTS, LABELS)
    assert 0 in result
    assert 1 in result
    assert -1 not in result  # noise never gets an entry


def test_label_all_clusters_structure():
    result = label_all_clusters(ALL_PATENTS, LABELS)
    for cluster_id, info in result.items():
        assert "cpc_group" in info
        assert "cpc_label" in info
        assert "keywords" in info
        assert "display_label" in info
        assert isinstance(info["keywords"], list)
        assert isinstance(info["display_label"], str)


def test_label_all_clusters_uses_provided_cpc_labels():
    cpc_labels = {"B22F10": "Metal Powder Processes", "B29C64": "Additive Manufacturing"}
    result = label_all_clusters(ALL_PATENTS, LABELS, cpc_labels=cpc_labels)
    assert result[0]["cpc_label"] == "Metal Powder Processes"
    assert result[1]["cpc_label"] == "Additive Manufacturing"
    assert "Metal Powder Processes" in result[0]["display_label"]
    assert "Additive Manufacturing" in result[1]["display_label"]


def test_label_all_clusters_falls_back_to_raw_code_without_cpc_labels():
    result = label_all_clusters(ALL_PATENTS, LABELS, cpc_labels=None)
    assert result[0]["cpc_label"] == "B22F10"
    assert result[1]["cpc_label"] == "B29C64"


def test_label_all_clusters_all_noise_returns_empty():
    labels = np.array([-1, -1, -1])
    result = label_all_clusters(ALL_PATENTS[:3], labels)
    assert result == {}


def test_label_all_clusters_noise_patents_excluded():
    labels_with_noise = np.array([0, 0, 0, 0, -1, 1, 1, 1, 1, -1])
    result = label_all_clusters(ALL_PATENTS, labels_with_noise)
    assert -1 not in result
    assert 0 in result
    assert 1 in result
