"""
Ayurvedic Intelligence System — Text Chunker
─────────────────────────────────────────────
Splits Documents into semantically meaningful chunks with
full metadata preservation, ready for embedding and FAISS indexing.

Strategy:
  1. Split text on paragraph boundaries first
  2. Merge small paragraphs / split large ones to hit target size
  3. Apply sliding overlap so context is not lost at boundaries
"""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass, field, asdict
from typing import Any

from engine.ingester import Document, DocumentMetadata

logger = logging.getLogger(__name__)

# ╔══════════════════════════════════════════════════════════════════╗
# ║  Data Structures                                               ║
# ╚══════════════════════════════════════════════════════════════════╝


@dataclass
class Chunk:
    """A single chunk ready for embedding."""
    chunk_id: str               # MD5 hash of text
    text: str                   # chunk content
    position: int               # index within the parent document
    source_name: str = ""
    source_type: str = "classical"
    chapter: str = ""
    year: str = ""
    doi: str = ""
    file_path: str = ""
    category: str = ""          # auto-detected: herb | symptom | dosha | diet | lifestyle

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Category Detection                                            ║
# ╚══════════════════════════════════════════════════════════════════╝

_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "herb": [
        "ashwagandha", "brahmi", "triphala", "turmeric", "neem",
        "tulsi", "shatavari", "guduchi", "amalaki", "ginger",
        "haritaki", "bibhitaki", "curcumin", "withania", "dravya",
        "aushadhi", "herb", "plant", "rasa", "guna", "vipaka", "veerya",
    ],
    "symptom": [
        "symptom", "lakshana", "nidana", "pain", "fever", "fatigue",
        "inflammation", "swelling", "insomnia", "anxiety", "bloating",
        "constipation", "diarrhea", "headache", "cough", "roga",
    ],
    "dosha": [
        "vata", "pitta", "kapha", "dosha", "prakriti", "tridosha",
        "vikriti", "constitution", "imbalance", "aggravat",
    ],
    "diet": [
        "diet", "ahara", "food", "nutrition", "pathya", "apathya",
        "meal", "recipe", "cooking", "taste", "rasa",
    ],
    "lifestyle": [
        "lifestyle", "dinacharya", "ritucharya", "yoga", "pranayama",
        "exercise", "sleep", "routine", "seasonal", "regimen",
    ],
}


def _detect_category(text: str) -> str:
    """Detect the dominant category of a chunk based on keyword density."""
    lower = text.lower()
    scores: dict[str, int] = {}
    for cat, keywords in _CATEGORY_KEYWORDS.items():
        scores[cat] = sum(1 for kw in keywords if kw in lower)
    if not scores:
        return ""
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] >= 2 else ""


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Chunking Logic                                                ║
# ╚══════════════════════════════════════════════════════════════════╝

def _split_into_paragraphs(text: str) -> list[str]:
    """Split text into paragraphs on double-newlines or blank lines."""
    paragraphs = re.split(r"\n\s*\n", text)
    return [p.strip() for p in paragraphs if p.strip()]


def _make_chunk_id(text: str) -> str:
    """Generate a stable, unique chunk id as MD5 hex digest."""
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def chunk_document(
    document: Document,
    chunk_size: int = 400,
    chunk_overlap: int = 80,
) -> list[Chunk]:
    """
    Split a Document into overlapping chunks preserving metadata.

    Strategy:
      1. Split text into paragraphs
      2. Greedily merge paragraphs until chunk_size is reached
      3. Apply overlap by including the last `chunk_overlap` chars
         of the previous chunk at the start of the next

    Args:
        document:       The Document to chunk.
        chunk_size:     Target chunk size in characters (default 400).
        chunk_overlap:  Overlap between consecutive chunks (default 80).

    Returns:
        List of Chunk objects with metadata and category auto-detected.
    """
    meta = document.metadata
    text = document.raw_text.strip()

    if not text:
        return []

    paragraphs = _split_into_paragraphs(text)

    # ── Merge paragraphs into raw chunks ──
    raw_chunks: list[str] = []
    current = ""

    for para in paragraphs:
        # If adding this paragraph would exceed chunk_size, flush
        if current and (len(current) + len(para) + 1) > chunk_size:
            raw_chunks.append(current)
            current = ""

        # If a single paragraph is bigger than chunk_size, split it
        if len(para) > chunk_size:
            if current:
                raw_chunks.append(current)
                current = ""
            # Split long paragraph into fixed-size pieces
            for i in range(0, len(para), chunk_size - chunk_overlap):
                piece = para[i : i + chunk_size]
                if piece.strip():
                    raw_chunks.append(piece.strip())
        else:
            current = f"{current}\n{para}".strip() if current else para

    if current:
        raw_chunks.append(current)

    # ── Apply overlap ──
    overlapped_chunks: list[str] = []
    for i, chunk_text in enumerate(raw_chunks):
        if i > 0 and chunk_overlap > 0:
            prev = raw_chunks[i - 1]
            overlap_text = prev[-chunk_overlap:]
            # Find a word boundary in the overlap
            space_idx = overlap_text.find(" ")
            if space_idx > 0:
                overlap_text = overlap_text[space_idx + 1:]
            chunk_text = f"{overlap_text} {chunk_text}"
        overlapped_chunks.append(chunk_text.strip())

    # ── Build Chunk objects ──
    chunks: list[Chunk] = []
    for i, text_content in enumerate(overlapped_chunks):
        if not text_content:
            continue
        chunks.append(
            Chunk(
                chunk_id=_make_chunk_id(text_content),
                text=text_content,
                position=i,
                source_name=meta.source_name,
                source_type=meta.source_type,
                chapter=meta.chapter,
                year=meta.year,
                doi=meta.doi,
                file_path=meta.file_path,
                category=_detect_category(text_content),
            )
        )

    logger.info(
        "Chunked '%s': %d chars → %d chunks",
        meta.source_name, len(document.raw_text), len(chunks),
    )
    return chunks


def chunk_documents(
    documents: list[Document],
    chunk_size: int = 400,
    chunk_overlap: int = 80,
) -> list[Chunk]:
    """Chunk multiple documents and return a flat list of all chunks."""
    all_chunks: list[Chunk] = []
    for doc in documents:
        all_chunks.extend(
            chunk_document(doc, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        )
    logger.info("Total: %d chunks from %d documents", len(all_chunks), len(documents))
    return all_chunks
