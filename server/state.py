from __future__ import annotations
from dataclasses import dataclass
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from src.api.models import SearchResult
    import pandas as pd


@dataclass
class AppState:
    """
    Singleton holding the current search results and derived data.
    Reset when a new search is run.
    """
    search_result: Any = None      # SearchResult | None
    semantic_result: Any = None    # SemanticResult | None
    dataframe: Any = None          # pd.DataFrame | None
    assignee_summary: Any = None   # pd.DataFrame | None
    cooccurrence_matrix: Any = None  # pd.DataFrame | None

    @property
    def is_loaded(self) -> bool:
        return self.search_result is not None

    def clear(self):
        self.search_result = None
        self.semantic_result = None
        self.dataframe = None
        self.assignee_summary = None
        self.cooccurrence_matrix = None


state = AppState()
