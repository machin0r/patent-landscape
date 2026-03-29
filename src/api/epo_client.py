import asyncio
import base64
import time
import httpx
from pydantic_settings import BaseSettings


class EPOSettings(BaseSettings):
    epo_consumer_key: str
    epo_consumer_secret: str
    model_config = {"env_file": ".env"}


class EPOClient:
    AUTH_URL = "https://ops.epo.org/3.2/auth/accesstoken"
    SEARCH_URL = "https://ops.epo.org/3.2/rest-services/published-data/search"
    BIBLIO_URL = "https://ops.epo.org/3.2/rest-services/published-data/publication/docdb"

    def __init__(self, consumer_key: str | None = None, consumer_secret: str | None = None):
        if consumer_key and consumer_secret:
            self._consumer_key = consumer_key
            self._consumer_secret = consumer_secret
        else:
            settings = EPOSettings()
            self._consumer_key = settings.epo_consumer_key
            self._consumer_secret = settings.epo_consumer_secret
        self._token: str | None = None
        self._token_expiry: float = 0
        self._client = httpx.AsyncClient(timeout=30.0)

    async def _ensure_token(self) -> str:
        if self._token and time.time() < self._token_expiry:
            return self._token
        credentials = base64.b64encode(
            f"{self._consumer_key}:{self._consumer_secret}".encode()
        ).decode()
        response = await self._client.post(
            self.AUTH_URL,
            headers={"Authorization": f"Basic {credentials}"},
            data={"grant_type": "client_credentials"},
        )
        response.raise_for_status()
        data = response.json()
        self._token = data["access_token"]
        self._token_expiry = time.time() + int(data.get("expires_in", 1200)) - 60
        return self._token

    async def search(
        self,
        query: str,
        cpc_code: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        max_results: int = 500,
    ) -> list[dict]:
        """
        Search EPO OPS. Returns list of raw publication reference dicts.
        Handles pagination (100 results per page max on EPO).
        Respects rate limits with backoff.
        """
        token = await self._ensure_token()
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}

        # Build CQL query
        cql_parts = [f'txt="{query}"']
        if cpc_code:
            codes = cpc_code.split("|")
            if len(codes) > 1:
                cql_parts.append("(" + " OR ".join(f'cpc="{c.strip()}"' for c in codes) + ")")
            else:
                cql_parts.append(f'cpc="{cpc_code}"')
        if date_from:
            date_from_clean = date_from.replace("-", "")
            date_to_clean = (date_to or "20991231").replace("-", "")
            cql_parts.append(f'pd within "{date_from_clean} {date_to_clean}"')
        cql = " and ".join(cql_parts)

        all_results = []
        range_start = 1
        page_size = 100  # EPO max per page

        while len(all_results) < max_results:
            range_end = min(range_start + page_size - 1, max_results)
            params = {"q": cql, "Range": f"{range_start}-{range_end}"}

            response = await self._client.get(
                self.SEARCH_URL, headers=headers, params=params
            )

            # Handle rate limiting
            if response.status_code == 403:
                retry_after = int(response.headers.get("Retry-After", 60))
                await asyncio.sleep(retry_after)
                continue

            if response.status_code == 404:
                break  # No more results

            response.raise_for_status()
            data = response.json()

            # Extract document references from search results
            search_result = data.get("ops:world-patent-data", {}).get("ops:biblio-search", {})
            result_list = search_result.get("ops:search-result", {}).get("ops:publication-reference", [])

            if not isinstance(result_list, list):
                result_list = [result_list]

            if not result_list:
                break

            all_results.extend(result_list)
            range_start = range_end + 1

            # Rate limit: max 30 req/min — add a small delay
            await asyncio.sleep(2.5)

        return all_results[:max_results]

    async def fetch_biblio(self, doc_ids: list[str]) -> list[dict]:
        """
        Fetch full bibliographic data for a list of document IDs.
        EPO allows fetching multiple docs at once (comma-separated, max ~20 at a time).
        """
        token = await self._ensure_token()
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        all_biblio = []

        # Batch into groups of 20
        for i in range(0, len(doc_ids), 20):
            batch = doc_ids[i : i + 20]
            doc_ref = ",".join(batch)
            url = f"{self.BIBLIO_URL}/{doc_ref}/biblio"

            response = await self._client.get(url, headers=headers)

            if response.status_code == 403:
                retry_after = int(response.headers.get("Retry-After", 60))
                await asyncio.sleep(retry_after)
                response = await self._client.get(url, headers=headers)

            response.raise_for_status()
            all_biblio.append(response.json())
            await asyncio.sleep(2.5)

        return all_biblio
