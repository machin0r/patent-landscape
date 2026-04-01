from src.api.models import SearchQuery, SearchResult
from src.semantic.pipeline import SemanticResult
import json
from pathlib import Path

PRESETS: dict[str, SearchQuery] = {
    "Additive Manufacturing": SearchQuery(query="additive manufacturing", cpc_code="B33Y|B29C64",  date_from="2015-01-01", date_to="2024-12-31", max_results=2000),
    "Lithium-Ion Batteries":  SearchQuery(query="lithium ion battery",   cpc_code="H01M10/0525", date_from="2015-01-01", date_to="2024-12-31", max_results=1000),
    "Green Hydrogen":         SearchQuery(query="hydrogen electrolysis",       cpc_code="C25B",     date_from="2018-01-01", date_to="2024-12-31", max_results=1000),
    "CRISPR Gene Editing":    SearchQuery(query="CRISPR",               cpc_code="C12N9/22",    date_from="2015-01-01", date_to="2024-12-31", max_results=1000),
    "Quantum Computing":      SearchQuery(query="quantum computing",     cpc_code="G06N10",      date_from="2018-01-01", date_to="2024-12-31", max_results=1000),
    "Autonomous Vehicles":    SearchQuery(query="autonomous vehicle",    cpc_code="B60W60",      date_from="2018-01-01", date_to="2024-12-31", max_results=1000),
    "Large Language Models":  SearchQuery(query="large language model",  cpc_code="G06N3/04",    date_from="2021-01-01", date_to="2024-12-31", max_results=1000),
}

_DATA_DIR = Path(__file__).parent.parent / "presets_data"


def load_preset_result(name: str) -> tuple[SearchResult, SemanticResult | None]:
    """Load preset patents and pre-computed semantic data if available."""
    slug = name.lower().replace(" ", "_")
    data = json.loads((_DATA_DIR / f"{slug}.json").read_text(encoding="utf-8"))
    result = SearchResult.model_validate(data)
    semantic = SemanticResult.from_dict(data["semantic"]) if "semantic" in data else None
    return result, semantic
