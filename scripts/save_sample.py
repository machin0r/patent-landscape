"""
One-shot script: fetch a small real EPO response and save to cache/sample_response.json.
Run with: .venv/Scripts/python.exe scripts/save_sample.py
"""
import asyncio
import json
from pathlib import Path
from src.api.epo_client import EPOClient

OUTPUT = Path(__file__).parent.parent / "cache" / "sample_response.json"


async def main():
    client = EPOClient()
    try:
        print("Authenticating...")
        await client._ensure_token()
        print(f"Token obtained: {client._token[:20]}...")

        print("Searching for 'binder jetting' (max 5 results)...")
        pub_refs = await client.search("binder jetting", max_results=5)
        print(f"Got {len(pub_refs)} publication references")

        from src.pipeline.parse import parse_search_results
        doc_ids = parse_search_results(pub_refs)
        print(f"Parsed doc IDs: {doc_ids}")

        print("Fetching biblio for first batch...")
        biblio = await client.fetch_biblio(doc_ids[:5])

        payload = {
            "pub_refs": pub_refs,
            "doc_ids": doc_ids,
            "biblio": biblio,
        }
        OUTPUT.write_text(json.dumps(payload, indent=2, default=str))
        print(f"\nSaved to {OUTPUT}")
        print("You can now inspect the real EPO response structure.")
    finally:
        await client._client.aclose()


asyncio.run(main())
