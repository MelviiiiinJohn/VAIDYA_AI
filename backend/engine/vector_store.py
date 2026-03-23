"""
Ayurvedic Intelligence System — FAISS Vector Store
───────────────────────────────────────────────────
Stores and retrieves Ayurvedic text chunks using Facebook AI
Similarity Search (FAISS) with inner-product scoring
(equivalent to cosine similarity when vectors are L2-normalised).

Persistence: index + metadata are saved to / loaded from disk so
that re-ingestion is not required on every restart.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Optional

import faiss
import numpy as np

from config import settings
from engine.embedder import embed_text, embed_texts, get_embedding_dimension

logger = logging.getLogger(__name__)


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Data Structures                                               ║
# ╚══════════════════════════════════════════════════════════════════╝

@dataclass
class ChunkMetadata:
    """Metadata stored alongside each vector in the index."""
    chunk_id: str                       # unique id for the chunk
    text: str                           # original text content
    source_title: str = ""              # e.g. "Charaka Samhita"
    source_type: str = "classical"      # classical | modern
    chapter: str = ""                   # chapter / section / PMID
    category: str = ""                  # herb | symptom | dosha | diet | lifestyle
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ChunkMetadata":
        return cls(**d)


@dataclass
class SearchResult:
    """A single search result returned by the vector store."""
    chunk_id: str
    text: str
    score: float                        # cosine similarity (0–1)
    metadata: ChunkMetadata


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Vector Store                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

class VectorStore:
    """
    FAISS-backed vector store with metadata sidecar.

    Usage:
        store = VectorStore()
        store.add_texts(["Ashwagandha is ...", ...], metadatas=[...])
        results = store.search("fatigue remedy", top_k=5)
        store.save()                    # persist to disk
        store = VectorStore.load()      # restore from disk
    """

    def __init__(
        self,
        index_dir: str | None = None,
        dimension: int | None = None,
    ):
        self._index_dir = Path(index_dir or settings.faiss_index_path)
        self._dimension = dimension or get_embedding_dimension()

        # Inner-product index (cosine similarity when vectors are normalised)
        self._index: faiss.IndexFlatIP = faiss.IndexFlatIP(self._dimension)

        # Ordered metadata list — position matches FAISS internal id
        self._metadata: list[ChunkMetadata] = []

        logger.info(
            "VectorStore initialised (dim=%d, index_dir=%s)",
            self._dimension,
            self._index_dir,
        )

    # ── Properties ───────────────────────────────────────────────

    @property
    def size(self) -> int:
        """Number of vectors currently in the index."""
        return self._index.ntotal

    @property
    def dimension(self) -> int:
        return self._dimension

    # ── Add ──────────────────────────────────────────────────────

    def add_texts(
        self,
        texts: list[str],
        metadatas: list[ChunkMetadata] | None = None,
    ) -> list[str]:
        """
        Embed and add a batch of texts to the index.

        Args:
            texts:      Raw text strings to embed and store.
            metadatas:  Optional parallel list of ChunkMetadata.
                        If omitted, minimal auto-generated metadata is used.

        Returns:
            List of chunk_ids for the newly added vectors.
        """
        if not texts:
            return []

        embeddings = embed_texts(texts)

        # Auto-generate metadata if not provided
        if metadatas is None:
            start_id = self.size
            metadatas = [
                ChunkMetadata(
                    chunk_id=f"chunk_{start_id + i}",
                    text=t,
                )
                for i, t in enumerate(texts)
            ]

        if len(texts) != len(metadatas):
            raise ValueError(
                f"texts ({len(texts)}) and metadatas ({len(metadatas)}) "
                f"must have the same length"
            )

        # Add to FAISS index
        self._index.add(embeddings)
        self._metadata.extend(metadatas)

        chunk_ids = [m.chunk_id for m in metadatas]
        logger.info("Added %d vectors (total=%d)", len(texts), self.size)
        return chunk_ids

    # ── Search ───────────────────────────────────────────────────

    def search(
        self,
        query: str,
        top_k: int = 5,
        min_score: float = 0.0,
        category_filter: str | None = None,
    ) -> list[SearchResult]:
        """
        Semantic search over the stored chunks.

        Args:
            query:            Natural-language search query.
            top_k:            Maximum number of results to return.
            min_score:        Minimum cosine similarity threshold.
            category_filter:  If set, only return results matching this category.

        Returns:
            Ranked list of SearchResult objects.
        """
        if self.size == 0:
            logger.warning("Search called on empty index.")
            return []

        query_vector = embed_text(query).reshape(1, -1)

        # Search more than top_k if filtering, to ensure we get enough results
        search_k = top_k * 3 if category_filter else top_k
        search_k = min(search_k, self.size)

        scores, indices = self._index.search(query_vector, search_k)

        results: list[SearchResult] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self._metadata):
                continue

            if score < min_score:
                continue

            meta = self._metadata[idx]

            if category_filter and meta.category != category_filter:
                continue

            results.append(
                SearchResult(
                    chunk_id=meta.chunk_id,
                    text=meta.text,
                    score=float(score),
                    metadata=meta,
                )
            )

            if len(results) >= top_k:
                break

        return results

    # ── Persistence ──────────────────────────────────────────────

    def save(self) -> None:
        """Persist the FAISS index and metadata to disk."""
        self._index_dir.mkdir(parents=True, exist_ok=True)

        index_path = self._index_dir / "index.faiss"
        meta_path = self._index_dir / "metadata.json"

        faiss.write_index(self._index, str(index_path))

        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(
                [m.to_dict() for m in self._metadata],
                f,
                ensure_ascii=False,
                indent=2,
            )

        logger.info(
            "Saved index (%d vectors) to %s", self.size, self._index_dir
        )

    @classmethod
    def load(cls, index_dir: str | None = None) -> "VectorStore":
        """Load a previously saved index from disk."""
        path = Path(index_dir or settings.faiss_index_path)
        index_path = path / "index.faiss"
        meta_path = path / "metadata.json"

        if not index_path.exists() or not meta_path.exists():
            logger.info("No saved index found at %s — creating fresh.", path)
            return cls(index_dir=str(path))

        store = cls.__new__(cls)
        store._index_dir = path
        store._index = faiss.read_index(str(index_path))
        store._dimension = store._index.d

        with open(meta_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        store._metadata = [ChunkMetadata.from_dict(d) for d in raw]

        logger.info(
            "Loaded index (%d vectors, dim=%d) from %s",
            store.size,
            store._dimension,
            path,
        )
        return store

    # ── Utilities ────────────────────────────────────────────────

    def get_stats(self) -> dict[str, Any]:
        """Return summary statistics about the vector store."""
        categories: dict[str, int] = {}
        source_types: dict[str, int] = {}

        for m in self._metadata:
            categories[m.category] = categories.get(m.category, 0) + 1
            source_types[m.source_type] = source_types.get(m.source_type, 0) + 1

        return {
            "total_vectors": self.size,
            "dimension": self._dimension,
            "categories": categories,
            "source_types": source_types,
            "index_dir": str(self._index_dir),
        }

    def clear(self) -> None:
        """Remove all vectors and metadata."""
        self._index = faiss.IndexFlatIP(self._dimension)
        self._metadata = []
        logger.info("Vector store cleared.")


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Module-Level Singleton                                        ║
# ╚══════════════════════════════════════════════════════════════════╝

_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """Return (or create) the singleton VectorStore instance."""
    global _store
    if _store is None:
        _store = VectorStore.load()
    return _store
