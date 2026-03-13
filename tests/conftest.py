import pytest
from pathlib import Path
from src.pipeline.cache import QueryCache


@pytest.fixture
def tmp_cache(tmp_path) -> QueryCache:
    """A QueryCache backed by a temp directory, isolated per test."""
    return QueryCache(cache_dir=tmp_path)
