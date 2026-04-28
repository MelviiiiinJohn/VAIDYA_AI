"""
Ayurvedic Intelligence System — Knowledge Graph Store (NetworkX)
────────────────────────────────────────────────────────────────
In-memory directed graph backed by NetworkX with JSON persistence.

The graph is now built from two external sources instead of Python
hardcoded lists:
  1. A bootstrap Ayurveda taxonomy JSON file.
  2. Scraped PubMed paper records saved as JSONL.
"""

from __future__ import annotations

import json
import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Optional

import networkx as nx

from config import settings
from engine.paper_repository import load_pubmed_records, load_taxonomy

logger = logging.getLogger(__name__)

_graph: Optional[nx.DiGraph] = None
_graph_path: Optional[Path] = None
_autosave_enabled = True
GRAPH_SCHEMA_VERSION = 2


def _get_graph_path() -> Path:
    global _graph_path
    if _graph_path is None:
        _graph_path = Path(settings.data_dir) / "graph.json"
    return _graph_path


def _load_graph(path: Path) -> nx.DiGraph:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return nx.node_link_graph(data, directed=True)


def get_graph() -> nx.DiGraph:
    global _graph
    if _graph is None:
        path = _get_graph_path()
        if path.exists():
            _graph = _load_graph(path)
            logger.info(
                "Loaded graph from %s (%d nodes, %d edges)",
                path,
                _graph.number_of_nodes(),
                _graph.number_of_edges(),
            )
        else:
            _graph = nx.DiGraph()
            logger.info("Created fresh in-memory graph.")
    return _graph


def _save_graph(g: nx.DiGraph | None = None) -> None:
    global _autosave_enabled
    if not _autosave_enabled:
        return

    g = g or get_graph()
    path = _get_graph_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = nx.node_link_data(g)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)


def _graph_requires_rebuild(g: nx.DiGraph) -> tuple[bool, str]:
    if g.number_of_nodes() == 0:
        return True, "empty_graph"

    schema_version = int(g.graph.get("schema_version", 0) or 0)
    if schema_version < GRAPH_SCHEMA_VERSION:
        return True, f"schema_version_{schema_version}"

    has_source_nodes = any(
        data.get("label") == "Source"
        for _, data in g.nodes(data=True)
    )
    if not has_source_nodes:
        return True, "missing_source_nodes"

    has_mentions = any(
        data.get("relationship") == "MENTIONS"
        for _, _, data in g.edges(data=True)
    )
    if not has_mentions:
        return True, "missing_mentions_edges"

    return False, ""


@contextmanager
def bulk_update(save_on_exit: bool = True) -> Iterator[None]:
    global _autosave_enabled
    previous = _autosave_enabled
    _autosave_enabled = False
    try:
        yield
    finally:
        _autosave_enabled = previous
        if previous and save_on_exit:
            _save_graph()


def close_driver() -> None:
    global _autosave_enabled, _graph
    if _graph is not None:
        previous = _autosave_enabled
        try:
            _autosave_enabled = True
            _save_graph(_graph)
        finally:
            _autosave_enabled = previous
        logger.info("Graph saved on shutdown.")


def clear_graph(persist: bool = True) -> None:
    global _autosave_enabled, _graph
    _graph = nx.DiGraph()
    if persist:
        previous = _autosave_enabled
        try:
            _autosave_enabled = True
            _save_graph(_graph)
        finally:
            _autosave_enabled = previous


def _add_node(label: str, name: str, **props: Any) -> str:
    g = get_graph()
    node_id = f"{label}:{name}"
    existing = g.nodes[node_id] if node_id in g else {}
    merged = {**existing, "label": label, "name": name, **props}
    g.add_node(node_id, **merged)
    return node_id


def _ensure_node(label: str, name: str, **props: Any) -> str:
    return _add_node(label, name, **props)


def _add_edge(
    from_label: str,
    from_name: str,
    to_label: str,
    to_name: str,
    rel_type: str,
    **props: Any,
) -> None:
    g = get_graph()
    src = f"{from_label}:{from_name}"
    dst = f"{to_label}:{to_name}"
    if src not in g:
        _add_node(from_label, from_name)
    if dst not in g:
        _add_node(to_label, to_name)
    g.add_edge(src, dst, relationship=rel_type, **props)


def add_symptom(
    name: str,
    description: str = "",
    severity_indicators: list[str] | None = None,
) -> str:
    _add_node(
        "Symptom",
        name,
        description=description,
        severity_indicators=severity_indicators or [],
    )
    _save_graph()
    return name


def add_dosha(
    name: str,
    qualities: list[str] | None = None,
    sub_types: list[str] | None = None,
) -> str:
    _add_node(
        "Dosha",
        name,
        qualities=qualities or [],
        sub_types=sub_types or [],
    )
    _save_graph()
    return name


def add_herb(
    sanskrit_name: str,
    common_name: str = "",
    hindi_name: str = "",
    rasa: str = "",
    guna: str = "",
    vipaka: str = "",
    veerya: str = "",
    description: str = "",
    aliases: list[str] | None = None,
    cautioned_age_groups: list[str] | None = None,
    contraindicated_age_groups: list[str] | None = None,
    age_notes: str = "",
) -> str:
    _add_node(
        "Herb",
        sanskrit_name,
        common_name=common_name,
        hindi_name=hindi_name,
        rasa=rasa,
        guna=guna,
        vipaka=vipaka,
        veerya=veerya,
        description=description,
        aliases=aliases or [],
        cautioned_age_groups=cautioned_age_groups or [],
        contraindicated_age_groups=contraindicated_age_groups or [],
        age_notes=age_notes,
    )
    _save_graph()
    return sanskrit_name


def add_condition(
    name: str,
    description: str = "",
    risk_level: str = "medium",
) -> str:
    _add_node(
        "Condition",
        name,
        description=description,
        risk_level=risk_level,
    )
    _save_graph()
    return name


def add_source(
    title: str,
    source_type: str = "classical",
    chapter: str = "",
    year: str = "",
    doi: str = "",
    **extra_props: Any,
) -> str:
    _add_node(
        "Source",
        title,
        source_type=source_type,
        chapter=chapter,
        year=year,
        doi=doi,
        **extra_props,
    )
    _save_graph()
    return title


def link_symptom_to_dosha(symptom_name: str, dosha_name: str) -> None:
    _add_edge("Symptom", symptom_name, "Dosha", dosha_name, "INDICATES")
    _save_graph()


def link_dosha_to_herb(
    dosha_name: str,
    herb_name: str,
    relationship_type: str = "PACIFIED_BY",
) -> None:
    _add_edge("Dosha", dosha_name, "Herb", herb_name, relationship_type)
    _save_graph()


def link_herb_to_contraindication(herb_name: str, condition_name: str) -> None:
    _add_edge(
        "Herb",
        herb_name,
        "Condition",
        condition_name,
        "CONTRAINDICATED_FOR",
    )
    _save_graph()


def link_herb_to_source(herb_name: str, source_title: str) -> None:
    _add_edge("Herb", herb_name, "Source", source_title, "CITED_IN")
    _save_graph()


def query_dosha_from_symptoms(symptom_list: list[str]) -> list[dict[str, Any]]:
    g = get_graph()
    dosha_scores: dict[str, int] = {}

    for symptom in symptom_list:
        src = f"Symptom:{symptom}"
        if src not in g:
            continue
        for _, dst, data in g.edges(src, data=True):
            if data.get("relationship") == "INDICATES" and dst.startswith("Dosha:"):
                dosha_name = g.nodes[dst].get("name", dst.split(":", 1)[1])
                dosha_scores[dosha_name] = dosha_scores.get(dosha_name, 0) + 1

    return sorted(
        [{"dosha": name, "symptom_count": count} for name, count in dosha_scores.items()],
        key=lambda item: item["symptom_count"],
        reverse=True,
    )


def query_herbs_for_dosha(dosha_name: str) -> list[dict[str, Any]]:
    g = get_graph()
    src = f"Dosha:{dosha_name}"
    if src not in g:
        return []

    herbs: list[dict[str, Any]] = []
    for _, dst, data in g.edges(src, data=True):
        if dst.startswith("Herb:"):
            herbs.append(
                {
                    "herb": g.nodes[dst].get("name", dst.split(":", 1)[1]),
                    "relationship": data.get("relationship", "PACIFIED_BY"),
                    **{
                        key: value
                        for key, value in g.nodes[dst].items()
                        if key not in ("label", "name")
                    },
                }
            )
    return herbs


def query_contraindications(herb_name: str) -> list[dict[str, Any]]:
    g = get_graph()
    src = f"Herb:{herb_name}"
    if src not in g:
        return []

    conditions: list[dict[str, Any]] = []
    for _, dst, data in g.edges(src, data=True):
        if (
            data.get("relationship") == "CONTRAINDICATED_FOR"
            and dst.startswith("Condition:")
        ):
            conditions.append(
                {
                    "condition": g.nodes[dst].get("name", dst.split(":", 1)[1]),
                    "risk_level": g.nodes[dst].get("risk_level", "medium"),
                }
            )
    return conditions


def query_herb_sources(herb_name: str) -> list[dict[str, Any]]:
    g = get_graph()
    src = f"Herb:{herb_name}"
    if src not in g:
        return []

    sources: list[dict[str, Any]] = []
    for _, dst, data in g.edges(src, data=True):
        if data.get("relationship") == "CITED_IN" and dst.startswith("Source:"):
            node = g.nodes[dst]
            sources.append(
                {
                    "title": node.get("name", dst.split(":", 1)[1]),
                    "source_type": node.get("source_type", "classical"),
                    "chapter": node.get("chapter", ""),
                    "year": node.get("year", ""),
                    "doi": node.get("doi", ""),
                }
            )
    return sources


def get_graph_stats() -> dict[str, Any]:
    g = get_graph()
    label_counts: dict[str, int] = {}
    for _, data in g.nodes(data=True):
        label = data.get("label", "Unknown")
        label_counts[label] = label_counts.get(label, 0) + 1
    return {
        "total_nodes": g.number_of_nodes(),
        "total_relationships": g.number_of_edges(),
        "node_counts": label_counts,
    }


def get_all_symptoms() -> list[str]:
    g = get_graph()
    symptoms: list[str] = []
    for _, data in g.nodes(data=True):
        if data.get("label") == "Symptom":
            name = data.get("name")
            if isinstance(name, str) and name:
                symptoms.append(name)
    return sorted(set(symptoms))


def _normalise_list(values: list[str] | None) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for value in values or []:
        item = str(value).strip()
        if not item:
            continue
        lowered = item.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        cleaned.append(item)
    return cleaned


def _seed_taxonomy(taxonomy: dict[str, Any]) -> dict[str, int]:
    herb_lookup = {
        herb.get("name", ""): herb
        for herb in taxonomy.get("herbs", [])
        if herb.get("name")
    }

    for dosha in taxonomy.get("doshas", []):
        add_dosha(
            dosha.get("name", ""),
            qualities=dosha.get("qualities", []),
            sub_types=dosha.get("sub_types", []),
        )

    for condition in taxonomy.get("conditions", []):
        add_condition(
            condition.get("name", ""),
            description=condition.get("description", ""),
            risk_level=condition.get("risk_level", "medium"),
        )

    for herb in taxonomy.get("herbs", []):
        add_herb(
            herb.get("name", ""),
            common_name=herb.get("common_name", ""),
            hindi_name=herb.get("hindi_name", ""),
            rasa=herb.get("rasa", ""),
            guna=herb.get("guna", ""),
            vipaka=herb.get("vipaka", ""),
            veerya=herb.get("veerya", ""),
            description=herb.get("description", ""),
            aliases=herb.get("aliases", []),
            cautioned_age_groups=herb.get("cautioned_age_groups", []),
            contraindicated_age_groups=herb.get("contraindicated_age_groups", []),
            age_notes=herb.get("age_notes", ""),
        )
        for condition_name in herb.get("contraindications", []):
            if f"Condition:{condition_name}" not in get_graph():
                add_condition(condition_name, description=f"Condition: {condition_name}")
            link_herb_to_contraindication(herb.get("name", ""), condition_name)

    for symptom in taxonomy.get("symptoms", []):
        add_symptom(
            symptom.get("name", ""),
            description=symptom.get("description", ""),
            severity_indicators=symptom.get(
                "severity_indicators",
                ["mild", "moderate", "severe"],
            ),
        )
        for dosha_name in symptom.get("doshas", []):
            link_symptom_to_dosha(symptom.get("name", ""), dosha_name)

    for dosha in taxonomy.get("doshas", []):
        for herb_name in dosha.get("pacifying_herbs", []):
            herb = herb_lookup.get(herb_name, {})
            if f"Herb:{herb_name}" not in get_graph():
                add_herb(herb_name, description=herb.get("description", f"Herb: {herb_name}"))
            link_dosha_to_herb(dosha.get("name", ""), herb_name, "PACIFIED_BY")

    return {
        "taxonomy_doshas": len(taxonomy.get("doshas", [])),
        "taxonomy_herbs": len(taxonomy.get("herbs", [])),
        "taxonomy_symptoms": len(taxonomy.get("symptoms", [])),
        "taxonomy_conditions": len(taxonomy.get("conditions", [])),
    }


def _source_name_for_record(record: Any) -> str:
    title = record.title.strip() if record.title else f"PubMed PMID:{record.pmid}"
    pmid = f"PMID:{record.pmid}" if record.pmid else "PMID:unknown"
    return f"{title} [{pmid}]"


def _ingest_pubmed_records(records: list[Any], taxonomy: dict[str, Any]) -> dict[str, int]:
    herb_lookup = {
        herb.get("name", "").lower(): herb
        for herb in taxonomy.get("herbs", [])
        if herb.get("name")
    }

    author_count = 0
    keyword_count = 0
    mesh_count = 0
    source_count = 0
    journal_count = 0

    for record in records:
        source_name = _source_name_for_record(record)
        source_count += 1
        add_source(
            source_name,
            source_type="modern",
            chapter=record.pmid,
            year=record.year,
            doi=record.doi,
            pmid=record.pmid,
            journal=record.journal,
            url=record.url,
            abstract=record.abstract,
            publication_types=record.publication_types,
        )

        if record.journal:
            journal_count += 1
            _ensure_node("Journal", record.journal)
            _add_edge("Source", source_name, "Journal", record.journal, "PUBLISHED_IN")

        for author in _normalise_list(record.authors):
            author_count += 1
            _ensure_node("Author", author)
            _add_edge("Author", author, "Source", source_name, "AUTHORED")

        for keyword in _normalise_list(record.keywords):
            keyword_count += 1
            _ensure_node("Keyword", keyword)
            _add_edge("Source", source_name, "Keyword", keyword, "HAS_KEYWORD")

        for mesh_term in _normalise_list(record.mesh_terms):
            mesh_count += 1
            _ensure_node("MeshTerm", mesh_term)
            _add_edge("Source", source_name, "MeshTerm", mesh_term, "HAS_MESH_TERM")

        for dosha_name in _normalise_list(record.doshas):
            if f"Dosha:{dosha_name}" not in get_graph():
                add_dosha(dosha_name)
            _add_edge("Source", source_name, "Dosha", dosha_name, "DISCUSSES")

        record_symptoms = _normalise_list(record.symptoms)
        record_conditions = _normalise_list(record.conditions)

        for symptom_name in record_symptoms:
            if f"Symptom:{symptom_name}" not in get_graph():
                add_symptom(
                    symptom_name,
                    description=f"Mentioned in PubMed paper {record.pmid}",
                    severity_indicators=["mild", "moderate", "severe"],
                )
            _add_edge("Source", source_name, "Symptom", symptom_name, "MENTIONS")

        for condition_name in record_conditions:
            if f"Condition:{condition_name}" not in get_graph():
                add_condition(
                    condition_name,
                    description=f"Mentioned in PubMed paper {record.pmid}",
                    risk_level="medium",
                )
            _add_edge("Source", source_name, "Condition", condition_name, "MENTIONS")

        for herb_name in _normalise_list(record.herbs):
            herb_meta = herb_lookup.get(herb_name.lower(), {})
            if f"Herb:{herb_name}" not in get_graph():
                add_herb(
                    herb_name,
                    common_name=herb_meta.get("common_name", ""),
                    hindi_name=herb_meta.get("hindi_name", ""),
                    rasa=herb_meta.get("rasa", ""),
                    guna=herb_meta.get("guna", ""),
                    vipaka=herb_meta.get("vipaka", ""),
                    veerya=herb_meta.get("veerya", ""),
                    description=herb_meta.get(
                        "description",
                        f"Mentioned in PubMed paper {record.pmid}",
                    ),
                    aliases=herb_meta.get("aliases", []),
                    cautioned_age_groups=herb_meta.get("cautioned_age_groups", []),
                    contraindicated_age_groups=herb_meta.get("contraindicated_age_groups", []),
                    age_notes=herb_meta.get("age_notes", ""),
                )

            link_herb_to_source(herb_name, source_name)
            for condition_name in record_conditions:
                _add_edge("Herb", herb_name, "Condition", condition_name, "STUDIED_FOR")
            for symptom_name in record_symptoms:
                _add_edge("Herb", herb_name, "Symptom", symptom_name, "MENTIONS")

    return {
        "pubmed_sources_loaded": source_count,
        "pubmed_author_links": author_count,
        "pubmed_keyword_links": keyword_count,
        "pubmed_mesh_links": mesh_count,
        "pubmed_journal_links": journal_count,
    }


def rebuild_graph_from_sources(
    *,
    persist: bool = True,
    manifest_path: str | Path | None = None,
    taxonomy_path: str | Path | None = None,
) -> dict[str, Any]:
    taxonomy = load_taxonomy(taxonomy_path)
    records = load_pubmed_records(manifest_path)

    clear_graph(persist=False)
    with bulk_update(save_on_exit=persist):
        taxonomy_counts = _seed_taxonomy(taxonomy)
        pubmed_counts = _ingest_pubmed_records(records, taxonomy)
        g = get_graph()
        g.graph["schema_version"] = GRAPH_SCHEMA_VERSION
        g.graph["graph_kind"] = "taxonomy_plus_pubmed"
        g.graph["pubmed_record_count"] = len(records)
        g.graph["taxonomy_symptom_count"] = len(taxonomy.get("symptoms", []))

    stats = get_graph_stats()
    stats.update(taxonomy_counts)
    stats.update(pubmed_counts)
    stats["status"] = "rebuilt"
    stats["manifest_path"] = str(manifest_path or settings.pubmed_manifest_path)
    stats["taxonomy_path"] = str(taxonomy_path or settings.graph_taxonomy_path)
    return stats


def seed_initial_data() -> dict[str, Any]:
    g = get_graph()
    requires_rebuild, reason = _graph_requires_rebuild(g)
    if not requires_rebuild:
        logger.info(
            "Graph already seeded and current (%d nodes, schema=%s) — skipping rebuild.",
            g.number_of_nodes(),
            g.graph.get("schema_version"),
        )
        return {
            "status": "already_seeded",
            "nodes": g.number_of_nodes(),
            "schema_version": g.graph.get("schema_version"),
        }

    logger.info("Building graph from taxonomy + scraped PubMed records (reason=%s) …", reason)
    stats = rebuild_graph_from_sources(persist=True)

    logger.info(
        "Graph build complete: %d nodes, %d edges",
        stats["total_nodes"],
        stats["total_relationships"],
    )
    return stats
