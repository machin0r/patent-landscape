import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.api.models import SearchQuery, PatentRecord
from src.pipeline.fetch import fetch_patents, patents_to_dataframe


# ---------------------------------------------------------------------------
# Shared test data
# ---------------------------------------------------------------------------

QUERY = SearchQuery(query="binder jetting", max_results=10)

PUB_REFS = [
    {"document-id": [{"@document-id-type": "epodoc", "doc-number": {"$": "EP1000001"}}]},
    {"document-id": [{"@document-id-type": "epodoc", "doc-number": {"$": "EP1000002"}}]},
]

BIBLIO_BATCH = {
    "ops:world-patent-data": {
        "exchange-documents": {
            "exchange-document": [
                {
                    "@country": "EP",
                    "@doc-number": "1000001",
                    "@kind": "A1",
                    "bibliographic-data": {
                        "invention-title": {"$": "Binder jetting patent one", "@lang": "en"},
                        "application-reference": {
                            "document-id": [{"@document-id-type": "epodoc", "doc-number": {"$": "EP20200001"}, "date": {"$": "20200101"}}]
                        },
                        "publication-reference": {
                            "document-id": [{"@document-id-type": "epodoc", "doc-number": {"$": "EP1000001"}, "date": {"$": "20210101"}}]
                        },
                        "parties": {
                            "applicants": {"applicant": [{"applicant-name": {"name": {"$": "ACME CORP"}}}]},
                            "inventors": {"inventor": [{"inventor-name": {"name": {"$": "SMITH JOHN"}}}]},
                        },
                        "patent-classifications": {
                            "patent-classification": [
                                {"classification-scheme": {"@scheme": "CPC"}, "classification-symbol": {"$": "B29C64/153"}},
                            ]
                        },
                    },
                },
                {
                    "@country": "EP",
                    "@doc-number": "1000002",
                    "@kind": "A1",
                    "bibliographic-data": {
                        "invention-title": {"$": "Binder jetting patent two", "@lang": "en"},
                        "application-reference": {
                            "document-id": [{"@document-id-type": "epodoc", "doc-number": {"$": "EP20200002"}, "date": {"$": "20200201"}}]
                        },
                        "publication-reference": {
                            "document-id": [{"@document-id-type": "epodoc", "doc-number": {"$": "EP1000002"}, "date": {"$": "20210201"}}]
                        },
                        "parties": {
                            "applicants": {"applicant": [{"applicant-name": {"name": {"$": "INNOVATE LTD"}}}]},
                            "inventors": {"inventor": [{"inventor-name": {"name": {"$": "DOE JANE"}}}]},
                        },
                        "patent-classifications": {
                            "patent-classification": [
                                {"classification-scheme": {"@scheme": "CPC"}, "classification-symbol": {"$": "B33Y10/00"}},
                            ]
                        },
                    },
                },
            ]
        }
    }
}


def make_mock_client(pub_refs=None, biblio_batches=None):
    """Build a mock EPOClient with controllable return values."""
    client = MagicMock()
    client.search = AsyncMock(return_value=pub_refs or PUB_REFS)
    client.fetch_biblio = AsyncMock(return_value=biblio_batches or [BIBLIO_BATCH])
    client._client = MagicMock()
    client._client.aclose = AsyncMock()
    return client


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_cache_miss_fetches_from_epo(tmp_path):
    mock_client = make_mock_client()

    with (
        patch("src.pipeline.fetch.EPOClient", return_value=mock_client),
        patch("src.pipeline.fetch.QueryCache", return_value=MagicMock(
            get=MagicMock(return_value=None),
            set=MagicMock(),
        )) as mock_cache_cls,
    ):
        result = await fetch_patents(QUERY)

    mock_client.search.assert_awaited_once()
    mock_client.fetch_biblio.assert_awaited_once_with(["EP1000001", "EP1000002"])
    assert result.fetched_count == 2
    assert result.patents[0].patent_id == "EP1000001A1"
    assert result.patents[1].patent_id == "EP1000002A1"


@pytest.mark.asyncio
async def test_cache_hit_skips_epo(tmp_path):
    cached_data = [
        {"patent_id": "EP1000001A1", "title": "Cached patent", "assignees": [], "inventors": [],
         "cpc_codes": [], "abstract": "", "filing_date": None, "publication_date": None, "citation_count": None},
    ]
    mock_client = make_mock_client()

    with (
        patch("src.pipeline.fetch.EPOClient", return_value=mock_client),
        patch("src.pipeline.fetch.QueryCache", return_value=MagicMock(
            get=MagicMock(return_value=cached_data),
            set=MagicMock(),
        )),
    ):
        result = await fetch_patents(QUERY)

    mock_client.search.assert_not_awaited()
    mock_client.fetch_biblio.assert_not_awaited()
    assert result.fetched_count == 1
    assert result.patents[0].patent_id == "EP1000001A1"


@pytest.mark.asyncio
async def test_result_is_cached_after_fetch(tmp_path):
    mock_cache = MagicMock(get=MagicMock(return_value=None), set=MagicMock())
    mock_client = make_mock_client()

    with (
        patch("src.pipeline.fetch.EPOClient", return_value=mock_client),
        patch("src.pipeline.fetch.QueryCache", return_value=mock_cache),
    ):
        await fetch_patents(QUERY)

    mock_cache.set.assert_called_once()
    call_args = mock_cache.set.call_args
    assert call_args.args[0] == "binder jetting"
    stored = call_args.args[1]
    assert isinstance(stored, list)
    assert len(stored) == 2


@pytest.mark.asyncio
async def test_cache_hit_on_second_call(tmp_path):
    """Full round-trip with a real QueryCache: second call must be a cache hit."""
    from src.pipeline.cache import QueryCache

    real_cache = QueryCache(cache_dir=tmp_path)
    mock_client = make_mock_client()

    with (
        patch("src.pipeline.fetch.EPOClient", return_value=mock_client),
        patch("src.pipeline.fetch.QueryCache", return_value=real_cache),
    ):
        result1 = await fetch_patents(QUERY)
        # Reset mock so we can detect if it gets called again
        mock_client.search.reset_mock()
        mock_client.fetch_biblio.reset_mock()
        result2 = await fetch_patents(QUERY)

    mock_client.search.assert_not_awaited()
    mock_client.fetch_biblio.assert_not_awaited()
    assert result1.fetched_count == result2.fetched_count
    assert [p.patent_id for p in result1.patents] == [p.patent_id for p in result2.patents]


@pytest.mark.asyncio
async def test_deduplication_applied(tmp_path):
    """If EPO returns the same doc ID twice, deduplicate removes it."""
    dup_refs = PUB_REFS + [PUB_REFS[0]]  # EP1000001 appears twice
    mock_client = make_mock_client(pub_refs=dup_refs)

    with (
        patch("src.pipeline.fetch.EPOClient", return_value=mock_client),
        patch("src.pipeline.fetch.QueryCache", return_value=MagicMock(
            get=MagicMock(return_value=None),
            set=MagicMock(),
        )),
    ):
        result = await fetch_patents(QUERY)

    # Both doc IDs are in the biblio batch, dedup runs on parsed records
    assert len(result.patents) == len({p.patent_id for p in result.patents})


@pytest.mark.asyncio
async def test_client_closed_on_success(tmp_path):
    mock_client = make_mock_client()

    with (
        patch("src.pipeline.fetch.EPOClient", return_value=mock_client),
        patch("src.pipeline.fetch.QueryCache", return_value=MagicMock(
            get=MagicMock(return_value=None), set=MagicMock(),
        )),
    ):
        await fetch_patents(QUERY)

    mock_client._client.aclose.assert_awaited_once()


@pytest.mark.asyncio
async def test_client_closed_on_error(tmp_path):
    mock_client = make_mock_client()
    mock_client.search.side_effect = RuntimeError("network failure")

    with (
        patch("src.pipeline.fetch.EPOClient", return_value=mock_client),
        patch("src.pipeline.fetch.QueryCache", return_value=MagicMock(
            get=MagicMock(return_value=None), set=MagicMock(),
        )),
        pytest.raises(RuntimeError),
    ):
        await fetch_patents(QUERY)

    mock_client._client.aclose.assert_awaited_once()


# ---------------------------------------------------------------------------
# patents_to_dataframe
# ---------------------------------------------------------------------------

def test_patents_to_dataframe_shape():
    patents = [
        PatentRecord(patent_id="EP1", title="A", filing_date="2020-01-01",
                     publication_date="2021-01-01", cpc_codes=["B29C64/153"]),
        PatentRecord(patent_id="EP2", title="B", filing_date="2019-06-15",
                     publication_date="2020-06-15", cpc_codes=["B33Y10/00"]),
    ]
    df = patents_to_dataframe(patents)
    assert len(df) == 2
    assert "filing_year" in df.columns
    assert df.loc[df["patent_id"] == "EP1", "filing_year"].iloc[0] == 2020


def test_patents_to_dataframe_empty():
    df = patents_to_dataframe([])
    assert df.empty
