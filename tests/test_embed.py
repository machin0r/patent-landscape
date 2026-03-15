import numpy as np
import pytest
from datetime import date
from unittest.mock import MagicMock, patch
from pathlib import Path

from src.api.models import PatentRecord
from src.semantic.embed import embed_patents, _texts_hash, _cache_path, CACHE_DIR


def make_patent(patent_id: str, title: str, abstract: str = "") -> PatentRecord:
    return PatentRecord(
        patent_id=patent_id,
        title=title,
        abstract=abstract,
        filing_date=date(2020, 1, 1),
        cpc_codes=["B29C64/153"],
        assignees=["Test Corp"],
    )


FAKE_PATENTS = [
    make_patent("EP001", "Binder Jetting for Ceramics", "A method using binder jetting to produce ceramic parts."),
    make_patent("EP002", "Laser Sintering Process", "Powder bed fusion using laser energy to sinter metal powder."),
    make_patent("EP003", "Thermal Inkjet Printing", "Droplet deposition method for metal fabrication."),
    make_patent("EP004", "Selective Laser Melting", "Full melting of powder bed using high-power laser."),
    make_patent("EP005", "Title Only Patent", ""),  # empty abstract
]

EMPTY_PATENT = make_patent("EP006", "", "")  # both empty


def fake_model_encode(texts, batch_size=32, show_progress_bar=False, normalize_embeddings=True):
    """Returns random normalised vectors of dim 384."""
    rng = np.random.RandomState(0)
    vecs = rng.randn(len(texts), 384).astype(np.float32)
    if normalize_embeddings:
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        vecs = vecs / norms
    return vecs


@pytest.fixture(autouse=True)
def no_cache(tmp_path, monkeypatch):
    """Redirect cache writes to a temp dir so tests don't pollute the real cache."""
    monkeypatch.setattr("src.semantic.embed.CACHE_DIR", tmp_path)
    yield tmp_path


ST_PATCH = "sentence_transformers.SentenceTransformer"


@patch(ST_PATCH)
def test_embed_returns_correct_shape(MockST, no_cache):
    mock_model = MagicMock()
    mock_model.encode.side_effect = fake_model_encode
    MockST.return_value = mock_model

    result = embed_patents(FAKE_PATENTS, cache_key="test_key")
    assert result.shape == (5, 384)


@patch(ST_PATCH)
def test_embed_loads_from_cache_on_second_call(MockST, no_cache):
    mock_model = MagicMock()
    mock_model.encode.side_effect = fake_model_encode
    MockST.return_value = mock_model

    embed_patents(FAKE_PATENTS, cache_key="test_cache_key")
    assert MockST.call_count == 1

    # Second call — should load from cache, not instantiate SentenceTransformer again
    embed_patents(FAKE_PATENTS, cache_key="test_cache_key")
    assert MockST.call_count == 1


@patch(ST_PATCH)
def test_embed_patent_with_empty_abstract_uses_title(MockST, no_cache):
    mock_model = MagicMock()
    mock_model.encode.side_effect = fake_model_encode
    MockST.return_value = mock_model

    patents = [make_patent("EP100", "Title Only", "")]
    result = embed_patents(patents, cache_key="title_only")

    # Should have called encode with 1 text (the title)
    assert result.shape == (1, 384)
    assert np.any(result[0] != 0)  # non-zero vector


@patch(ST_PATCH)
def test_embed_patent_with_empty_title_and_abstract_gets_zero_vector(MockST, no_cache):
    mock_model = MagicMock()
    mock_model.encode.side_effect = fake_model_encode
    MockST.return_value = mock_model

    patents = [EMPTY_PATENT]
    result = embed_patents(patents, cache_key="all_empty")

    assert result.shape == (1, 384)
    assert np.all(result[0] == 0)


@patch(ST_PATCH)
def test_embed_normalised_vectors(MockST, no_cache):
    mock_model = MagicMock()
    mock_model.encode.side_effect = fake_model_encode
    MockST.return_value = mock_model

    result = embed_patents(FAKE_PATENTS[:4], cache_key="norm_test")

    for i in range(4):
        norm = np.linalg.norm(result[i])
        assert abs(norm - 1.0) < 1e-5, f"Vector {i} not normalised: norm={norm}"


@patch(ST_PATCH)
def test_embed_mixed_empty_and_non_empty(MockST, no_cache):
    """Batch with some empty-text patents: empties get zeros, others get real embeddings."""
    mock_model = MagicMock()
    mock_model.encode.side_effect = fake_model_encode
    MockST.return_value = mock_model

    patents = [
        make_patent("EP200", "Real Title", "Real abstract content here."),
        EMPTY_PATENT,
        make_patent("EP201", "Another Real Title", "More abstract content."),
    ]
    result = embed_patents(patents, cache_key="mixed")

    assert result.shape == (3, 384)
    assert np.any(result[0] != 0)   # real embedding
    assert np.all(result[1] == 0)   # zero vector
    assert np.any(result[2] != 0)   # real embedding


def test_texts_hash_is_deterministic():
    texts = ["hello", "world", "patent"]
    assert _texts_hash(texts) == _texts_hash(texts)


def test_texts_hash_differs_for_different_inputs():
    assert _texts_hash(["a", "b"]) != _texts_hash(["a", "c"])
