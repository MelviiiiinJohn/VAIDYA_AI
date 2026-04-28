"""
Rebuild the FAISS vector store from the current corpus directory.

Example:
    python backend/scripts/rebuild_vector_store.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from engine.pipeline import ingest_corpus  # noqa: E402
from engine.vector_store import get_vector_store  # noqa: E402


def main() -> None:
    result = ingest_corpus(reset_index=True)
    result["vector_store"] = get_vector_store().get_stats()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
