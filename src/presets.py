from src.api.models import SearchQuery, SearchResult
import json
from pathlib import Path

PRESETS: dict[str, SearchQuery] = {
    "Additive Manufacturing": SearchQuery(query="additive manufacturing", cpc_code="B33Y", date_from="2015-01-01", date_to="2024-12-31", max_results=500),
    "Battery Technology":     SearchQuery(query="battery",               cpc_code="H01M", date_from="2015-01-01", date_to="2024-12-31", max_results=500),
    "Carbon Capture":         SearchQuery(query="carbon capture",        cpc_code=None,   date_from="2015-01-01", date_to="2024-12-31", max_results=500),
    "Large Language Models":  SearchQuery(query="large language model",  cpc_code=None,   date_from="2018-01-01", date_to="2024-12-31", max_results=500),
    "Nuclear Fusion":         SearchQuery(query="nuclear fusion",        cpc_code=None,   date_from="2015-01-01", date_to="2024-12-31", max_results=500),
    "Electric Vehicles":      SearchQuery(query="electric vehicle",      cpc_code="B60L", date_from="2015-01-01", date_to="2024-12-31", max_results=500),
    "Solar Energy":           SearchQuery(query="solar energy",          cpc_code=None,   date_from="2015-01-01", date_to="2024-12-31", max_results=500),
}

_DATA_DIR = Path(__file__).parent.parent / "presets_data"


def load_preset_result(name: str) -> SearchResult:
    slug = name.lower().replace(" ", "_")
    data = json.loads((_DATA_DIR / f"{slug}.json").read_text(encoding="utf-8"))
    return SearchResult.model_validate(data)
