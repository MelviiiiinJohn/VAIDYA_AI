"""
Helpers for loading the external Ayurveda taxonomy and scraped PubMed records.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from config import settings

_CLINICAL_TERM_RE = re.compile(
    r"\b("
    r"pain|disease|disorder|syndrome|cancer|inflammation|arthritis|diabetes|"
    r"anxiety|insomnia|obesity|hypertension|depression|pcos|fever|cough|"
    r"infection|wound|ulcer|rash|eczema|psoriasis|renal|kidney|liver|thyroid|"
    r"fatigue|memory|cognition|sleep|stress|digestive|urinary"
    r")\b",
    re.IGNORECASE,
)


@dataclass
class PaperRecord:
    pmid: str = ""
    title: str = ""
    abstract: str = ""
    journal: str = ""
    year: str = ""
    doi: str = ""
    url: str = ""
    authors: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    mesh_terms: list[str] = field(default_factory=list)
    publication_types: list[str] = field(default_factory=list)
    herbs: list[str] = field(default_factory=list)
    conditions: list[str] = field(default_factory=list)
    symptoms: list[str] = field(default_factory=list)
    doshas: list[str] = field(default_factory=list)


def load_taxonomy(path: str | Path | None = None) -> dict[str, Any]:
    taxonomy_path = Path(path or settings.graph_taxonomy_path)
    if not taxonomy_path.exists():
        return {"doshas": [], "herbs": [], "symptoms": [], "conditions": []}

    with taxonomy_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    data.setdefault("doshas", [])
    data.setdefault("herbs", [])
    data.setdefault("symptoms", [])
    data.setdefault("conditions", [])
    return data


def _unique_casefold(values: list[str]) -> list[str]:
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

    for phrase in record.get("mesh_terms", []) or []:
        if _CLINICAL_TERM_RE.search(phrase) and phrase.lower() not in {item.lower() for item in herbs}:
            conditions.append(phrase.strip())

    for phrase in record.get("keywords", []) or []:
        if _CLINICAL_TERM_RE.search(phrase) and phrase.lower() not in {item.lower() for item in herbs}:
            conditions.append(phrase.strip())

    return {
        "herbs": _unique_casefold(herbs),
        "doshas": _unique_casefold(doshas),
        "symptoms": _unique_casefold(symptoms),
        "conditions": _unique_casefold(conditions),
    }


def load_pubmed_records(manifest_path: str | Path | None = None) -> list[PaperRecord]:
    path = Path(manifest_path or settings.pubmed_manifest_path)
    if not path.exists():
        return []

    taxonomy = load_taxonomy()
    records: list[PaperRecord] = []

    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            payload = line.strip()
            if not payload:
                continue

            raw = json.loads(payload)
            inferred = infer_taxonomy_mentions(raw, taxonomy)
            record = PaperRecord(
                pmid=str(raw.get("pmid", "")).strip(),
                title=str(raw.get("title", "")).strip(),
                abstract=str(raw.get("abstract", "")).strip(),
                journal=str(raw.get("journal", "")).strip(),
                year=str(raw.get("year", "")).strip(),
                doi=str(raw.get("doi", "")).strip(),
                url=str(raw.get("url", "")).strip(),
                authors=_unique_casefold(raw.get("authors", []) or []),
                keywords=_unique_casefold(raw.get("keywords", []) or []),
                mesh_terms=_unique_casefold(raw.get("mesh_terms", []) or []),
                publication_types=_unique_casefold(raw.get("publication_types", []) or []),
                herbs=_unique_casefold(raw.get("herbs", []) or inferred["herbs"]),
                conditions=_unique_casefold(raw.get("conditions", []) or inferred["conditions"]),
                symptoms=_unique_casefold(raw.get("symptoms", []) or inferred["symptoms"]),
                doshas=_unique_casefold(raw.get("doshas", []) or inferred["doshas"]),
            )
            records.append(record)

    return records
