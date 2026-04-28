"""
Rebuild the NetworkX knowledge graph from the taxonomy JSON and PubMed manifest.

Example:
    python backend/scripts/rebuild_knowledge_graph.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from config import settings  # noqa: E402
from engine.graph_store import rebuild_graph_from_sources  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rebuild the Ayurvedic knowledge graph.")
    parser.add_argument(
        "--manifest-path",
        default=settings.pubmed_manifest_path,
        help="JSONL manifest path written by scrape_pubmed.py",
    )
    parser.add_argument(
        "--taxonomy-path",
        default=settings.graph_taxonomy_path,
        help="Bootstrap taxonomy JSON path",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = rebuild_graph_from_sources(
        persist=True,
        manifest_path=args.manifest_path,
        taxonomy_path=args.taxonomy_path,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
