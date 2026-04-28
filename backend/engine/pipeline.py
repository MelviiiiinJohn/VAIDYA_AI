"""
Ayurvedic Intelligence System — Corpus Ingestion Pipeline
──────────────────────────────────────────────────────────
End-to-end pipeline: reads files from data/corpus/,
ingests → chunks → embeds → stores in FAISS → saves to disk.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from config import settings
from engine.ingester import ingest_directory
from engine.chunker import chunk_documents
from engine.vector_store import ChunkMetadata, get_vector_store

logger = logging.getLogger(__name__)


def ingest_corpus(
    corpus_dir: str | None = None,
    chunk_size: int = 400,
    chunk_overlap: int = 80,
    reset_index: bool = False,
) -> dict[str, Any]:
    """
    Full ingestion pipeline:
      1. Read all PDF/text files from ``corpus_dir``
      2. Extract text and detect metadata
      3. Chunk into overlapping segments
      4. Embed and add to FAISS vector store
      5. Persist to disk

    Args:
        corpus_dir:    Directory containing corpus files.
                       Defaults to ``<data_dir>/corpus``.
        chunk_size:    Target chunk size in characters.
        chunk_overlap: Character overlap between chunks.
        reset_index:   Clear the existing FAISS index before re-indexing.

    Returns:
        Summary dict with keys:
          files_processed, total_chunks, source_breakdown, errors
    """
    dir_path = Path(corpus_dir or f"{settings.data_dir}/corpus")

    if not dir_path.exists():
        dir_path.mkdir(parents=True, exist_ok=True)
        logger.warning(
            "Corpus directory %s was empty — created it. "
            "Add PDF/TXT files and re-run.", dir_path
        )
        return {
            "files_processed": 0,
            "total_chunks": 0,
            "source_breakdown": {},
            "errors": [f"No files found in {dir_path}"],
        }

    # ── Step 1: Ingest ──
    logger.info("═══ Ingestion pipeline starting ═══")
    documents = ingest_directory(dir_path)

    if not documents:
        return {
            "files_processed": 0,
            "total_chunks": 0,
            "source_breakdown": {},
            "errors": [f"No supported files found in {dir_path}"],
        }

    # ── Step 2: Chunk ──
    chunks = chunk_documents(documents, chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    if not chunks:
        return {
            "files_processed": len(documents),
            "total_chunks": 0,
            "source_breakdown": {},
            "errors": ["Documents produced no chunks (empty text?)"],
        }

    # ── Step 3: Embed + Store ──
    store = get_vector_store()
    if reset_index:
        logger.info("Resetting vector store before ingestion.")
        store.clear()

    texts = [c.text for c in chunks]
    metadatas = [
        ChunkMetadata(
            chunk_id=c.chunk_id,
            text=c.text,
            source_title=c.source_name,
            source_type=c.source_type,
            chapter=c.chapter,
            category=c.category,
            tags=[c.year, c.doi] if (c.year or c.doi) else [],
        )
        for c in chunks
    ]

    store.add_texts(texts, metadatas=metadatas)

    # ── Step 4: Save to disk ──
    store.save()

    # ── Build summary ──
    source_breakdown: dict[str, int] = {}
    for c in chunks:
        key = f"{c.source_name} ({c.source_type})"
        source_breakdown[key] = source_breakdown.get(key, 0) + 1

    summary = {
        "files_processed": len(documents),
        "total_chunks": len(chunks),
        "source_breakdown": source_breakdown,
        "reset_index": reset_index,
        "errors": [],
    }

    logger.info(
        "═══ Ingestion complete: %d files → %d chunks ═══",
        len(documents), len(chunks),
    )
    return summary
