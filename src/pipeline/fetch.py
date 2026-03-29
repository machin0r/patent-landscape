import asyncio
import logging
import pandas as pd
from src.api.epo_client import EPOClient
from src.api.models import SearchQuery, SearchResult, PatentRecord
from src.pipeline.cache import QueryCache
from src.pipeline.parse import parse_search_results, parse_biblio_response, deduplicate

logger = logging.getLogger(__name__)


async def fetch_patents(
    query: SearchQuery,
    epo_consumer_key: str | None = None,
    epo_consumer_secret: str | None = None,
) -> SearchResult:
    """
    Main entry point. Returns SearchResult.
    1. Check cache.
    2. If miss, call EPO search.
    3. Parse doc IDs from search results.
    4. Fetch biblio for each doc ID.
    5. Parse into PatentRecords.
    6. Deduplicate.
    7. Cache result.
    8. Return.
    """
    cache = QueryCache()

    cached = cache.get(query.query, query.cpc_code, query.date_from, query.date_to)
    if cached is not None:
        patents = [PatentRecord(**p) for p in cached]
        logger.info("Cache hit for query '%s': %d patents", query.query, len(patents))
        return SearchResult(
            query=query,
            patents=patents,
            total_count=len(patents),
            fetched_count=len(patents),
        )

    client = EPOClient(epo_consumer_key, epo_consumer_secret)
    try:
        raw_search = await client.search(
            query=query.query,
            cpc_code=query.cpc_code,
            date_from=query.date_from,
            date_to=query.date_to,
            max_results=query.max_results,
        )

        doc_ids = parse_search_results(raw_search)
        logger.info("Found %d document IDs for query '%s'", len(doc_ids), query.query)

        raw_biblio = await client.fetch_biblio(doc_ids)

        patents = []
        for batch in raw_biblio:
            patents.extend(parse_biblio_response(batch))

        patents = deduplicate(patents)
        logger.info("Parsed %d unique patents", len(patents))

        cache.set(
            query.query,
            [p.model_dump(mode="json") for p in patents],
            query.cpc_code,
            query.date_from,
            query.date_to,
        )

        return SearchResult(
            query=query,
            patents=patents,
            total_count=len(patents),
            fetched_count=len(patents),
        )
    finally:
        await client._client.aclose()


def fetch_patents_sync(query: SearchQuery) -> SearchResult:
    """Synchronous wrapper for use in Streamlit."""
    return asyncio.run(fetch_patents(query))


def patents_to_dataframe(patents: list[PatentRecord]) -> pd.DataFrame:
    """Convert patent list to DataFrame for viz."""
    records = [p.model_dump() for p in patents]
    df = pd.DataFrame(records)
    if not df.empty:
        df["filing_date"] = pd.to_datetime(df["filing_date"])
        df["publication_date"] = pd.to_datetime(df["publication_date"])
        df["filing_year"] = df["filing_date"].dt.year
    return df
