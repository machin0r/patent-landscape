import hashlib
import json
from pathlib import Path
from diskcache import Cache

CACHE_DIR = Path(__file__).parent.parent.parent / "cache"


class QueryCache:
    def __init__(self, cache_dir: Path = CACHE_DIR):
        self.cache = Cache(str(cache_dir))

    def _make_key(self, query: str, cpc_code: str | None, date_from: str | None, date_to: str | None) -> str:
        """Deterministic cache key from query parameters."""
        raw = json.dumps({"q": query, "cpc": cpc_code, "from": date_from, "to": date_to}, sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()

    def get(self, query: str, cpc_code: str | None = None, date_from: str | None = None, date_to: str | None = None) -> list[dict] | None:
        key = self._make_key(query, cpc_code, date_from, date_to)
        return self.cache.get(key)

    def set(self, query: str, data: list[dict], cpc_code: str | None = None, date_from: str | None = None, date_to: str | None = None, expire: int = 86400 * 7) -> None:
        key = self._make_key(query, cpc_code, date_from, date_to)
        self.cache.set(key, data, expire=expire)

    def clear(self) -> None:
        self.cache.clear()
