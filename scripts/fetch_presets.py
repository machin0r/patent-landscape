"""
Run this script once locally (with EPO credentials in .env) to generate
the pre-computed preset data files committed to the repository.

Usage:
    python scripts/fetch_presets.py
"""
import json
import sys
from pathlib import Path

# Ensure project root is on the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.presets import PRESETS
from src.pipeline.fetch import fetch_patents_sync
from src.semantic.pipeline import run_semantic_pipeline

DATA_DIR = Path(__file__).parent.parent / "presets_data"
DATA_DIR.mkdir(exist_ok=True)


def main() -> None:
    for name, query in PRESETS.items():
        slug = name.lower().replace(" ", "_")
        out_path = DATA_DIR / f"{slug}.json"
        print(f"Fetching '{name}'...", end=" ", flush=True)
        result = fetch_patents_sync(query)
        print(f"{result.fetched_count} patents", flush=True)

        # Build output with patent data
        output = result.model_dump(mode="json")

        # Run semantic pipeline and include pre-computed results
        if len(result.patents) >= 10:
            print(f"  Running semantic pipeline...", end=" ", flush=True)
            semantic = run_semantic_pipeline(result.patents)
            output["semantic"] = semantic.to_dict()
            print(f"{semantic.n_clusters} clusters", flush=True)

        out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
        print(f"  -> {out_path.name}")
    print("Done. Commit the presets_data/ directory.")


if __name__ == "__main__":
    main()
