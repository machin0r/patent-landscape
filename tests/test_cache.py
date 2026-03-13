import pytest
import tempfile
from pathlib import Path
from src.pipeline.cache import QueryCache


@pytest.fixture
def cache(tmp_path):
    return QueryCache(cache_dir=tmp_path)


def test_store_and_retrieve(cache):
    data = [{"patent_id": "EP1234567", "title": "Test patent"}]
    cache.set("binder jetting", data)
    result = cache.get("binder jetting")
    assert result == data


def test_cache_miss_returns_none(cache):
    result = cache.get("nonexistent query")
    assert result is None


def test_clear(cache):
    cache.set("binder jetting", [{"patent_id": "EP1"}])
    cache.clear()
    assert cache.get("binder jetting") is None


def test_same_params_same_key(cache):
    data = [{"patent_id": "EP1"}]
    cache.set("binder jetting", data, cpc_code="B29C", date_from="2020-01-01", date_to="2023-12-31")
    result = cache.get("binder jetting", cpc_code="B29C", date_from="2020-01-01", date_to="2023-12-31")
    assert result == data


def test_different_params_different_keys(cache):
    data_a = [{"patent_id": "EP1"}]
    data_b = [{"patent_id": "EP2"}]
    cache.set("binder jetting", data_a, cpc_code="B29C")
    cache.set("binder jetting", data_b, cpc_code="H01L")
    assert cache.get("binder jetting", cpc_code="B29C") == data_a
    assert cache.get("binder jetting", cpc_code="H01L") == data_b


def test_none_vs_missing_cpc_same_key(cache):
    data = [{"patent_id": "EP1"}]
    cache.set("query", data, cpc_code=None)
    assert cache.get("query") == data
    assert cache.get("query", cpc_code=None) == data


def test_different_queries_different_keys(cache):
    cache.set("binder jetting", [{"patent_id": "EP1"}])
    cache.set("laser sintering", [{"patent_id": "EP2"}])
    assert cache.get("binder jetting") != cache.get("laser sintering")
