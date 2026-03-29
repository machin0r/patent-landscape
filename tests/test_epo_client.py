import pytest
import time
from unittest.mock import patch
from pytest_httpx import HTTPXMock
from src.api.epo_client import EPOClient, EPOSettings

AUTH_URL = "https://ops.epo.org/3.2/auth/accesstoken"
SEARCH_URL = "https://ops.epo.org/3.2/rest-services/published-data/search"
BIBLIO_BASE = "https://ops.epo.org/3.2/rest-services/published-data/publication/docdb"

FAKE_SETTINGS = EPOSettings(epo_consumer_key="testkey", epo_consumer_secret="testsecret")

TOKEN_RESPONSE = {
    "access_token": "fake-token-abc",
    "expires_in": "1200",
    "token_type": "Bearer",
}

SEARCH_RESPONSE_TWO = {
    "ops:world-patent-data": {
        "ops:biblio-search": {
            "ops:search-result": {
                "ops:publication-reference": [
                    {"document-id": {"doc-number": {"$": "EP1000001"}}},
                    {"document-id": {"doc-number": {"$": "EP1000002"}}},
                ]
            }
        }
    }
}

SEARCH_RESPONSE_ONE = {
    "ops:world-patent-data": {
        "ops:biblio-search": {
            "ops:search-result": {
                # Single result — dict, not list (EPO quirk)
                "ops:publication-reference": {"document-id": {"doc-number": {"$": "EP1000001"}}}
            }
        }
    }
}

BIBLIO_RESPONSE = {
    "ops:world-patent-data": {
        "exchange-documents": {
            "exchange-document": {
                "@country": "EP",
                "@doc-number": "1000001",
                "bibliographic-data": {
                    "invention-title": {"$": "Test patent title", "@lang": "en"},
                }
            }
        }
    }
}


def make_client() -> EPOClient:
    """Build an EPOClient without loading .env (settings injected directly)."""
    client = EPOClient.__new__(EPOClient)
    import httpx
    client._client = httpx.AsyncClient(timeout=30.0)
    client._token = None
    client._token_expiry = 0
    client._consumer_key = FAKE_SETTINGS.epo_consumer_key
    client._consumer_secret = FAKE_SETTINGS.epo_consumer_secret
    return client


# Search GET responses are registered without url= because pytest-httpx does exact
# URL matching and search requests include dynamic query params (?q=...&Range=...).
# Auth is POST so there's no ambiguity — any GET matches a search mock.

@pytest.mark.asyncio
async def test_token_fetched_on_first_call(httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=AUTH_URL, method="POST", json=TOKEN_RESPONSE)
    httpx_mock.add_response(method="GET", status_code=404)  # search → no results

    client = make_client()
    with patch("asyncio.sleep"):
        await client.search("binder jetting", max_results=10)

    assert client._token == "fake-token-abc"
    await client._client.aclose()


@pytest.mark.asyncio
async def test_token_cached_no_reauth(httpx_mock: HTTPXMock):
    """Second call within expiry window must not hit AUTH_URL again."""
    httpx_mock.add_response(url=AUTH_URL, method="POST", json=TOKEN_RESPONSE)
    httpx_mock.add_response(method="GET", json=SEARCH_RESPONSE_TWO)
    httpx_mock.add_response(method="GET", status_code=404)

    client = make_client()
    with patch("asyncio.sleep"):
        await client.search("binder jetting", max_results=10)

    # Call _ensure_token again — should reuse cached token, no new POST
    token = await client._ensure_token()
    assert token == "fake-token-abc"

    auth_requests = [r for r in httpx_mock.get_requests() if str(r.url) == AUTH_URL]
    assert len(auth_requests) == 1
    await client._client.aclose()


@pytest.mark.asyncio
async def test_expired_token_triggers_reauth(httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=AUTH_URL, method="POST", json=TOKEN_RESPONSE)

    client = make_client()
    # Prime with an already-expired token
    client._token = "old-token"
    client._token_expiry = time.time() - 1

    token = await client._ensure_token()
    assert token == "fake-token-abc"
    await client._client.aclose()


@pytest.mark.asyncio
async def test_search_pagination_stops_on_404(httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=AUTH_URL, method="POST", json=TOKEN_RESPONSE)
    httpx_mock.add_response(method="GET", json=SEARCH_RESPONSE_TWO)
    httpx_mock.add_response(method="GET", status_code=404)

    client = make_client()
    with patch("asyncio.sleep"):
        results = await client.search("binder jetting", max_results=500)

    assert len(results) == 2
    await client._client.aclose()


@pytest.mark.asyncio
async def test_search_single_result_normalised_to_list(httpx_mock: HTTPXMock):
    """EPO returns a dict (not list) when there is only one result — must still work."""
    httpx_mock.add_response(url=AUTH_URL, method="POST", json=TOKEN_RESPONSE)
    httpx_mock.add_response(method="GET", json=SEARCH_RESPONSE_ONE)
    httpx_mock.add_response(method="GET", status_code=404)

    client = make_client()
    with patch("asyncio.sleep"):
        results = await client.search("binder jetting", max_results=500)

    assert len(results) == 1
    await client._client.aclose()


@pytest.mark.asyncio
async def test_search_retries_on_403(httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=AUTH_URL, method="POST", json=TOKEN_RESPONSE)
    httpx_mock.add_response(method="GET", status_code=403, headers={"Retry-After": "1"})
    httpx_mock.add_response(method="GET", json=SEARCH_RESPONSE_TWO)
    httpx_mock.add_response(method="GET", status_code=404)

    client = make_client()
    with patch("asyncio.sleep"):
        results = await client.search("binder jetting", max_results=500)

    assert len(results) == 2
    await client._client.aclose()


@pytest.mark.asyncio
async def test_fetch_biblio_batches_in_20s(httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=AUTH_URL, method="POST", json=TOKEN_RESPONSE)

    # 25 doc IDs → 2 batches; biblio URLs have no query params so exact match works
    doc_ids = [f"EP{i:07d}" for i in range(25)]
    batch1 = ",".join(doc_ids[:20])
    batch2 = ",".join(doc_ids[20:])

    httpx_mock.add_response(url=f"{BIBLIO_BASE}/{batch1}/biblio", method="GET", json=BIBLIO_RESPONSE)
    httpx_mock.add_response(url=f"{BIBLIO_BASE}/{batch2}/biblio", method="GET", json=BIBLIO_RESPONSE)

    client = make_client()
    with patch("asyncio.sleep"):
        results = await client.fetch_biblio(doc_ids)

    assert len(results) == 2
    await client._client.aclose()


@pytest.mark.asyncio
async def test_fetch_biblio_retries_on_403(httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=AUTH_URL, method="POST", json=TOKEN_RESPONSE)

    doc_ids = ["EP1000001"]
    url = f"{BIBLIO_BASE}/{doc_ids[0]}/biblio"

    httpx_mock.add_response(url=url, method="GET", status_code=403, headers={"Retry-After": "1"})
    httpx_mock.add_response(url=url, method="GET", json=BIBLIO_RESPONSE)

    client = make_client()
    with patch("asyncio.sleep"):
        results = await client.fetch_biblio(doc_ids)

    assert len(results) == 1
    await client._client.aclose()
