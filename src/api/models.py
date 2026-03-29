from pydantic import BaseModel, Field
from datetime import date


class PatentRecord(BaseModel):
    patent_id: str
    title: str
    filing_date: date | None = None
    publication_date: date | None = None
    assignees: list[str] = Field(default_factory=list)
    inventors: list[str] = Field(default_factory=list)
    cpc_codes: list[str] = Field(default_factory=list)
    abstract: str = ""
    citation_count: int | None = None


class SearchQuery(BaseModel):
    query: str
    cpc_code: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    max_results: int = Field(default=500, le=5000)


class SearchResult(BaseModel):
    query: SearchQuery
    patents: list[PatentRecord]
    total_count: int
    fetched_count: int
