"""
Scrape Ayurvedic PubMed papers and store them in two formats:
  1. JSONL manifest for graph construction.
  2. Plain-text corpus files for the existing ingestion pipeline.

Example:
    python backend/scripts/scrape_pubmed.py --retmax 1000
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
DEFAULT_MANIFEST_PATH = BACKEND_DIR / "data" / "pubmed" / "papers.jsonl"
DEFAULT_CORPUS_DIR = BACKEND_DIR / "data" / "corpus" / "pubmed"
DEFAULT_TAXONOMY_PATH = BACKEND_DIR / "data" / "bootstrap" / "ayurvedic_taxonomy.json"
DEFAULT_QUERY = (
    '("Ayurveda"[Title/Abstract] OR "Ayurvedic"[Title/Abstract] '
    'OR "Ayurvedic Medicine"[Title/Abstract])'
)
MEDLINE_DATE_YEAR_RE = re.compile(r"(19|20)\d{2}")
CLINICAL_TERM_RE = re.compile(
    r"\b("
    r"pain|disease|disorder|syndrome|cancer|inflammation|arthritis|diabetes|"
    r"anxiety|insomnia|obesity|hypertension|depression|pcos|fever|cough|"
    r"infection|wound|ulcer|rash|eczema|psoriasis|renal|kidney|liver|thyroid|"
    r"fatigue|memory|cognition|sleep|stress|digestive|urinary"
    r")\b",
    re.IGNORECASE,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scrape PubMed Ayurveda papers.")
    parser.add_argument("--query", default=DEFAULT_QUERY, help="PubMed search query.")
    parser.add_argument("--retmax", type=int, default=1000, help="Maximum PubMed records to fetch.")
    parser.add_argument("--batch-size", type=int, default=100, help="EFetch batch size.")
    parser.add_argument("--delay-seconds", type=float, default=0.34, help="Delay between NCBI requests.")
    parser.add_argument("--email", default="", help="Optional contact email sent to NCBI.")
    parser.add_argument("--tool-name", default="vaidya-ai-pubmed-scraper", help="NCBI tool parameter.")
    parser.add_argument(
        "--manifest-path",
        default=str(DEFAULT_MANIFEST_PATH),
        help="Output JSONL manifest path.",
    )
    parser.add_argument(
        "--corpus-dir",
        default=str(DEFAULT_CORPUS_DIR),
        help="Output directory for .txt paper exports.",
    )
    parser.add_argument(
        "--taxonomy-path",
        default=str(DEFAULT_TAXONOMY_PATH),
        help="Ayurveda taxonomy JSON used for entity inference.",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Append only new PMIDs if the manifest already exists.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Rewrite the manifest instead of appending.",
    )
    return parser.parse_args()


def load_taxonomy(path: str | Path) -> dict[str, Any]:
    taxonomy_path = Path(path)
    if not taxonomy_path.exists():
        return {"doshas": [], "herbs": [], "symptoms": [], "conditions": []}
    with taxonomy_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    data.setdefault("doshas", [])
    data.setdefault("herbs", [])
    data.setdefault("symptoms", [])
    data.setdefault("conditions", [])
    return data


def unique_casefold(values: list[str]) -> list[str]:
    output: list[str] = []
    seen: set[str] = set()
    for value in values:
        item = str(value).strip()
        if not item:
            continue
        key = item.casefold()
        if key in seen:
            continue
        seen.add(key)
        output.append(item)
    return output


def infer_taxonomy_mentions(record: dict[str, Any], taxonomy: dict[str, Any]) -> dict[str, list[str]]:
    combined_parts = [
        str(record.get("title", "")),
        str(record.get("abstract", "")),
        " ".join(record.get("keywords", []) or []),
        " ".join(record.get("mesh_terms", []) or []),
    ]
    combined_text = " ".join(part for part in combined_parts if part).lower()

    herbs: list[str] = []
    for herb in taxonomy.get("herbs", []):
        name = herb.get("name", "").strip()
        aliases = [name, *(herb.get("aliases", []) or []), herb.get("common_name", "")]
        if any(alias and alias.lower() in combined_text for alias in aliases):
            herbs.append(name)

    doshas: list[str] = []
    for dosha in taxonomy.get("doshas", []):
        name = dosha.get("name", "").strip()
        if name and name.lower() in combined_text:
            doshas.append(name)

    symptoms: list[str] = []
    for symptom in taxonomy.get("symptoms", []):
        name = symptom.get("name", "").strip()
        if name and name.lower() in combined_text:
            symptoms.append(name)

    conditions: list[str] = []
    for condition in taxonomy.get("conditions", []):
        name = condition.get("name", "").strip()
        if name and name.lower() in combined_text:
            conditions.append(name)

    herb_names_lower = {item.lower() for item in herbs}
    for phrase in (record.get("mesh_terms", []) or []) + (record.get("keywords", []) or []):
        candidate = str(phrase).strip()
        if candidate and CLINICAL_TERM_RE.search(candidate) and candidate.lower() not in herb_names_lower:
            conditions.append(candidate)

    return {
        "herbs": unique_casefold(herbs),
        "doshas": unique_casefold(doshas),
        "symptoms": unique_casefold(symptoms),
        "conditions": unique_casefold(conditions),
    }


def http_get(url: str, params: dict[str, Any], *, timeout: float = 60.0) -> str:
    full_url = f"{url}?{urlencode(params, doseq=True)}"
    request = Request(full_url, headers={"User-Agent": "Vaidya-AI PubMed scraper"})
    with urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8")


def _text_from_element(element: ET.Element | None) -> str:
    if element is None:
        return ""
    return "".join(element.itertext()).strip()


def _extract_year(article: ET.Element) -> str:
    year = article.findtext(".//JournalIssue/PubDate/Year")
    if year:
        return year.strip()

    medline_date = article.findtext(".//JournalIssue/PubDate/MedlineDate", default="")
    match = MEDLINE_DATE_YEAR_RE.search(medline_date or "")
    return match.group(0) if match else ""


def _extract_authors(article: ET.Element) -> list[str]:
    authors: list[str] = []
    for author in article.findall(".//AuthorList/Author"):
        collective = author.findtext("CollectiveName")
        if collective:
            authors.append(collective.strip())
            continue

        last_name = author.findtext("LastName", default="").strip()
        fore_name = author.findtext("ForeName", default="").strip()
        if last_name or fore_name:
            authors.append(" ".join(part for part in [fore_name, last_name] if part).strip())
    return authors


def _extract_list(article: ET.Element, path: str) -> list[str]:
    values = []
    for element in article.findall(path):
        value = _text_from_element(element)
        if value:
            values.append(value)
    return values


def _build_record(article: ET.Element, taxonomy: dict[str, Any]) -> dict[str, Any]:
    pmid = article.findtext(".//MedlineCitation/PMID", default="").strip()
    title = _text_from_element(article.find(".//ArticleTitle"))

    abstract_parts: list[str] = []
    for abstract_node in article.findall(".//Abstract/AbstractText"):
        label = abstract_node.attrib.get("Label", "").strip()
        text = _text_from_element(abstract_node)
        if not text:
            continue
        abstract_parts.append(f"{label}: {text}" if label else text)

    keywords = _extract_list(article, ".//KeywordList/Keyword")
    mesh_terms = _extract_list(article, ".//MeshHeadingList/MeshHeading/DescriptorName")
    publication_types = _extract_list(article, ".//PublicationTypeList/PublicationType")

    doi = ""
    for article_id in article.findall(".//PubmedData/ArticleIdList/ArticleId"):
        if article_id.attrib.get("IdType") == "doi":
            doi = (article_id.text or "").strip()
            break

    record = {
        "pmid": pmid,
        "title": title,
        "abstract": "\n".join(abstract_parts).strip(),
        "journal": article.findtext(".//Journal/Title", default="").strip(),
        "year": _extract_year(article),
        "doi": doi,
        "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
        "authors": _extract_authors(article),
        "keywords": keywords,
        "mesh_terms": mesh_terms,
        "publication_types": publication_types,
    }
    record.update(infer_taxonomy_mentions(record, taxonomy))
    return record


def search_pmids(args: argparse.Namespace) -> list[str]:
    params = {
        "db": "pubmed",
        "term": args.query,
        "retmax": args.retmax,
        "retmode": "json",
        "sort": "relevance",
        "tool": args.tool_name,
    }
    if args.email:
        params["email"] = args.email

    payload = json.loads(http_get(ESEARCH_URL, params, timeout=60.0))
    return payload.get("esearchresult", {}).get("idlist", [])


def fetch_records(pmids: list[str], args: argparse.Namespace) -> list[dict[str, Any]]:
    taxonomy = load_taxonomy(args.taxonomy_path)
    records: list[dict[str, Any]] = []

    for start in range(0, len(pmids), args.batch_size):
        batch = pmids[start : start + args.batch_size]
        params = {
            "db": "pubmed",
            "id": ",".join(batch),
            "retmode": "xml",
            "tool": args.tool_name,
        }
        if args.email:
            params["email"] = args.email

        xml_text = http_get(EFETCH_URL, params, timeout=120.0)
        root = ET.fromstring(xml_text)

        for article in root.findall(".//PubmedArticle"):
            records.append(_build_record(article, taxonomy))

        if start + args.batch_size < len(pmids):
            time.sleep(args.delay_seconds)

    return records


def _existing_pmids(manifest_path: Path) -> set[str]:
    if not manifest_path.exists():
        return set()

    pmids: set[str] = set()
    with manifest_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            payload = line.strip()
            if not payload:
                continue
            try:
                pmid = str(json.loads(payload).get("pmid", "")).strip()
            except json.JSONDecodeError:
                continue
            if pmid:
                pmids.add(pmid)
    return pmids


def write_manifest(records: list[dict[str, Any]], manifest_path: Path, *, overwrite: bool) -> int:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    existing = set() if overwrite else _existing_pmids(manifest_path)
    mode = "w" if overwrite else "a"
    written = 0

    with manifest_path.open(mode, encoding="utf-8") as handle:
        for record in records:
            pmid = str(record.get("pmid", "")).strip()
            if not pmid or pmid in existing:
                continue
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            existing.add(pmid)
            written += 1

    return written


def write_corpus_text(records: list[dict[str, Any]], corpus_dir: Path) -> int:
    corpus_dir.mkdir(parents=True, exist_ok=True)
    written = 0

    for record in records:
        pmid = str(record.get("pmid", "")).strip()
        if not pmid:
            continue

        path = corpus_dir / f"pubmed_{pmid}.txt"
        lines = [
            f"TITLE: {record.get('title', '')}",
            f"PMID: {pmid}",
            f"DOI: {record.get('doi', '')}",
            f"JOURNAL: {record.get('journal', '')}",
            f"YEAR: {record.get('year', '')}",
            f"AUTHORS: {'; '.join(record.get('authors', []) or [])}",
            f"KEYWORDS: {'; '.join(record.get('keywords', []) or [])}",
            f"MESH_TERMS: {'; '.join(record.get('mesh_terms', []) or [])}",
            f"PUBLICATION_TYPES: {'; '.join(record.get('publication_types', []) or [])}",
            f"URL: {record.get('url', '')}",
            "",
            "ABSTRACT:",
            record.get("abstract", "").strip(),
        ]
        path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
        written += 1

    return written


def main() -> None:
    args = parse_args()
    manifest_path = Path(args.manifest_path)
    corpus_dir = Path(args.corpus_dir)

    if args.overwrite and manifest_path.exists():
        manifest_path.unlink()

    pmids = search_pmids(args)
    if args.resume:
        existing = _existing_pmids(manifest_path)
        pmids = [pmid for pmid in pmids if pmid not in existing]

    print(f"Found {len(pmids)} PubMed IDs to fetch.")
    if not pmids:
        return

    records = fetch_records(pmids, args)

    manifest_written = write_manifest(records, manifest_path, overwrite=args.overwrite)
    corpus_written = write_corpus_text(records, corpus_dir)

    unique_herbs = sorted(
        {
            herb
            for record in records
            for herb in (record.get("herbs", []) or [])
            if herb
        }
    )

    print(
        json.dumps(
            {
                "pmids_requested": len(pmids),
                "records_fetched": len(records),
                "manifest_written": manifest_written,
                "corpus_files_written": corpus_written,
                "unique_herbs_detected": len(unique_herbs),
                "manifest_path": str(manifest_path),
                "corpus_dir": str(corpus_dir),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
