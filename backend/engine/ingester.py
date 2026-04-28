"""
Ayurvedic Intelligence System — Document Ingester
──────────────────────────────────────────────────
Accepts PDF and plain-text files, extracts raw text, and
returns Document objects annotated with source metadata.

PDF extraction uses PyMuPDF (fitz) with automatic OCR
fallback via pytesseract for scanned / image-heavy pages.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

TEXT_HEADER_PATTERN = re.compile(r"^([A-Z_]+):\s*(.*)$")
TEXT_HEADER_KEYS = {
    "TITLE",
    "AUTHORS",
    "SOURCE",
    "JOURNAL",
    "YEAR",
    "DOI",
    "PMID",
    "KEYWORDS",
    "MESH_TERMS",
    "PUBLICATION_TYPES",
    "URL",
}

# ╔══════════════════════════════════════════════════════════════════╗
# ║  Data Structures                                               ║
# ╚══════════════════════════════════════════════════════════════════╝


@dataclass
class DocumentMetadata:
    """Provenance metadata attached to every ingested document."""
    source_name: str = ""           # e.g. "Charaka Samhita"
    source_type: str = "classical"  # "classical" | "modern"
    chapter: str = ""               # chapter / section
    year: str = ""                  # publication year (modern)
    doi: str = ""                   # DOI for modern papers
    file_path: str = ""             # original file path
    total_pages: int = 0            # page count (PDFs)


@dataclass
class Document:
    """A single ingested document with raw text and metadata."""
    raw_text: str
    metadata: DocumentMetadata
    page_texts: list[str] = field(default_factory=list)  # per-page text


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Source-name Detection                                         ║
# ╚══════════════════════════════════════════════════════════════════╝

# Known classical texts — matched against filename or text content
CLASSICAL_SOURCES = {
    "charaka":    ("Charaka Samhita", "classical"),
    "caraka":     ("Charaka Samhita", "classical"),
    "sushruta":   ("Sushruta Samhita", "classical"),
    "susruta":    ("Sushruta Samhita", "classical"),
    "ashtanga":   ("Ashtanga Hridayam", "classical"),
    "astanga":    ("Ashtanga Hridayam", "classical"),
    "hridayam":   ("Ashtanga Hridayam", "classical"),
    "hridaya":    ("Ashtanga Hridayam", "classical"),
    "bhavaprakash": ("Bhavaprakasha Nighantu", "classical"),
    "nighantu":   ("Bhavaprakasha Nighantu", "classical"),
    "dravyaguna": ("Dravyaguna Vijnana", "classical"),
    "madhava":    ("Madhava Nidana", "classical"),
    "yogaratnakara": ("Yogaratnakara", "classical"),
    "sharangadhara": ("Sharangadhara Samhita", "classical"),
}


def _detect_source_from_filename(filename: str) -> tuple[str, str]:
    """Try to identify the source from the file name."""
    lower = filename.lower()
    for key, (name, stype) in CLASSICAL_SOURCES.items():
        if key in lower:
            return name, stype
    return "", ""


def _detect_source_from_text(text: str) -> tuple[str, str]:
    """Scan the first ~2000 chars of text for known source identifiers."""
    snippet = text[:2000].lower()
    for key, (name, stype) in CLASSICAL_SOURCES.items():
        if key in snippet:
            return name, stype
    return "", ""


def _detect_chapter(text: str) -> str:
    """Try to extract chapter / section info from the text."""
    patterns = [
        r"(?:chapter|adhyaya|sthana)\s*[:\-–]?\s*(\d+)",
        r"(?:section|paricheda)\s*[:\-–]?\s*(\d+)",
        r"(?:chapter|adhyaya)\s+(\w[\w\s]{0,40})",
    ]
    snippet = text[:3000].lower()
    for pat in patterns:
        m = re.search(pat, snippet, re.IGNORECASE)
        if m:
            return m.group(1).strip().title()
    return ""


def _detect_doi(text: str) -> str:
    """Extract DOI from text if present."""
    m = re.search(r"(10\.\d{4,}/[^\s]+)", text[:5000])
    return m.group(1).rstrip(".,;)") if m else ""


def _detect_year(text: str) -> str:
    """Extract publication year from text."""
    snippet = text[:3000]
    m = re.search(r"(?:published|year|©|copyright)\s*:?\s*((?:19|20)\d{2})", snippet, re.IGNORECASE)
    if m:
        return m.group(1)
    # Fallback: look for a standalone 4-digit year in the first 1000 chars
    m = re.search(r"\b((?:19|20)\d{2})\b", snippet[:1000])
    return m.group(1) if m else ""


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Text Extraction                                               ║
# ╚══════════════════════════════════════════════════════════════════╝

def _extract_text_from_pdf(path: Path) -> tuple[str, list[str], int]:
    """
    Extract text from a PDF using PyMuPDF.
    Falls back to OCR (pytesseract) for pages with very little text.

    Returns:
        (full_text, per_page_texts, page_count)
    """
    import fitz  # PyMuPDF

    doc = fitz.open(str(path))
    page_texts: list[str] = []
    ocr_used = False

    for page in doc:
        text = page.get_text("text").strip()

        # If a page has very little text, it may be a scanned image
        if len(text) < 50:
            text = _ocr_page(page) or text
            if text:
                ocr_used = True

        page_texts.append(text)

    doc.close()

    full_text = "\n\n".join(page_texts)
    if ocr_used:
        logger.info("OCR was used for some pages in %s", path.name)

    return full_text, page_texts, len(page_texts)


def _ocr_page(page) -> str:
    """
    Attempt OCR on a single PDF page using pytesseract.
    Returns extracted text or empty string if pytesseract is unavailable.
    """
    try:
        import pytesseract
        from PIL import Image
        import io

        # Render page to an image at 300 DPI
        pix = page.get_pixmap(dpi=300)
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))

        text = pytesseract.image_to_string(img, lang="eng+san")
        return text.strip()
    except ImportError:
        logger.debug("pytesseract not installed — skipping OCR.")
        return ""
    except Exception as exc:
        logger.warning("OCR failed: %s", exc)
        return ""


def _extract_text_from_txt(path: Path) -> tuple[str, dict[str, str]]:
    """Read a plain text file with encoding fallback."""
    text = ""
    for encoding in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
        try:
            text = path.read_text(encoding=encoding)
            break
        except (UnicodeDecodeError, ValueError):
            continue
    if not text:
        text = path.read_text(errors="replace")

    header: dict[str, str] = {}
    lines = text.splitlines()
    body_start = 0
    abstract_prefix = ""

    for idx, raw_line in enumerate(lines):
        line = raw_line.strip()
        if not line:
            body_start = idx + 1
            if header:
                break
            continue

        if line.upper().startswith("ABSTRACT:"):
            abstract_prefix = line.split(":", 1)[1].strip()
            body_start = idx + 1
            break

        match = TEXT_HEADER_PATTERN.match(line)
        if not match:
            break

        key = match.group(1).strip()
        if key not in TEXT_HEADER_KEYS:
            break
        header[key] = match.group(2).strip()
        body_start = idx + 1

    body = "\n".join(lines[body_start:]).strip()
    if abstract_prefix:
        body = f"{abstract_prefix}\n{body}".strip()

    return (body or text).strip(), header


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Public API                                                    ║
# ╚══════════════════════════════════════════════════════════════════╝

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".text", ".md"}


def ingest_file(file_path: str | Path) -> Document:
    """
    Ingest a single file (PDF or text) and return a Document
    with extracted text and auto-detected metadata.

    Args:
        file_path: Path to the file to ingest.

    Returns:
        Document with raw_text and metadata populated.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. "
            f"Supported: {', '.join(SUPPORTED_EXTENSIONS)}"
        )

    logger.info("Ingesting: %s", path.name)

    # ── Extract text ──
    page_texts: list[str] = []
    total_pages = 0
    text_headers: dict[str, str] = {}

    if ext == ".pdf":
        raw_text, page_texts, total_pages = _extract_text_from_pdf(path)
    else:
        raw_text, text_headers = _extract_text_from_txt(path)

    if not raw_text.strip():
        logger.warning("No text extracted from %s", path.name)

    # ── Detect metadata ──
    source_name, source_type = _detect_source_from_filename(path.stem)
    if not source_name:
        source_name, source_type = _detect_source_from_text(raw_text)

    # Default source name to filename if not detected
    if not source_name:
        source_name = path.stem.replace("_", " ").replace("-", " ").title()

    header_title = text_headers.get("TITLE", "").strip() if ext != ".pdf" else ""
    header_journal = (
        text_headers.get("JOURNAL", "").strip()
        or text_headers.get("SOURCE", "").strip()
        if ext != ".pdf"
        else ""
    )
    header_pmid = text_headers.get("PMID", "").strip() if ext != ".pdf" else ""
    chapter = header_pmid or _detect_chapter(raw_text)
    doi = (
        text_headers.get("DOI", "").strip()
        if ext != ".pdf" and text_headers.get("DOI", "").strip()
        else _detect_doi(raw_text)
    )
    year = (
        text_headers.get("YEAR", "").strip()
        if ext != ".pdf" and text_headers.get("YEAR", "").strip()
        else _detect_year(raw_text)
    )

    if header_title:
        source_name = header_title
    elif header_journal and source_name == path.stem.replace("_", " ").replace("-", " ").title():
        source_name = header_journal

    # If DOI or year is present, it's likely a modern paper
    if (doi or year) and source_type == "classical":
        # Only override if we didn't explicitly match a classical source
        if not any(k in path.stem.lower() for k in CLASSICAL_SOURCES):
            source_type = "modern"
    if header_pmid or header_journal:
        source_type = "modern"

    metadata = DocumentMetadata(
        source_name=source_name,
        source_type=source_type,
        chapter=chapter,
        year=year,
        doi=doi,
        file_path=str(path),
        total_pages=total_pages,
    )

    logger.info(
        "Ingested %s: %d chars, source=%s (%s)",
        path.name, len(raw_text), source_name, source_type,
    )

    return Document(
        raw_text=raw_text,
        metadata=metadata,
        page_texts=page_texts,
    )


def ingest_directory(dir_path: str | Path) -> list[Document]:
    """
    Ingest all supported files from a directory.

    Args:
        dir_path: Path to directory containing corpus files.

    Returns:
        List of Document objects.
    """
    path = Path(dir_path)
    if not path.is_dir():
        raise NotADirectoryError(f"Not a directory: {path}")

    documents: list[Document] = []
    files = sorted(
        f for f in path.rglob("*")
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    if not files:
        logger.warning("No supported files found in %s", path)
        return documents

    logger.info("Found %d files in %s", len(files), path)

    for file in files:
        try:
            doc = ingest_file(file)
            documents.append(doc)
        except Exception as exc:
            logger.error("Failed to ingest %s: %s", file.name, exc)

    return documents
