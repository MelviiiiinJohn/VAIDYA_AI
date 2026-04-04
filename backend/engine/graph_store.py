"""
Ayurvedic Intelligence System — Knowledge Graph Store (NetworkX)
────────────────────────────────────────────────────────────────
In-memory directed graph backed by NetworkX with JSON persistence.
Replaces Neo4j for zero-config, Render-friendly deployment.

Persistence: the graph is serialised to ``data/graph.json`` on every
write operation and loaded on startup if the file exists.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Optional

import networkx as nx

from config import settings

logger = logging.getLogger(__name__)

# ╔══════════════════════════════════════════════════════════════════╗
# ║  Graph Singleton                                               ║
# ╚══════════════════════════════════════════════════════════════════╝

_graph: Optional[nx.DiGraph] = None
_graph_path: Optional[Path] = None


def _get_graph_path() -> Path:
    """Return the path to the persisted graph JSON file."""
    global _graph_path
    if _graph_path is None:
        _graph_path = Path(settings.data_dir) / "graph.json"
    return _graph_path


def get_graph() -> nx.DiGraph:
    """Return (or create) the singleton DiGraph instance."""
    global _graph
    if _graph is None:
        path = _get_graph_path()
        if path.exists():
            _graph = _load_graph(path)
            logger.info(
                "Loaded graph from %s (%d nodes, %d edges)",
                path, _graph.number_of_nodes(), _graph.number_of_edges(),
            )
        else:
            _graph = nx.DiGraph()
            logger.info("Created fresh in-memory graph.")
    return _graph


def _save_graph(g: nx.DiGraph | None = None) -> None:
    """Persist the graph to disk as JSON."""
    g = g or get_graph()
    path = _get_graph_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    data = nx.node_link_data(g)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _load_graph(path: Path) -> nx.DiGraph:
    """Load a graph from disk."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return nx.node_link_graph(data, directed=True)


def close_driver() -> None:
    """No-op (kept for API compatibility with main.py lifespan)."""
    global _graph
    if _graph is not None:
        _save_graph(_graph)
        logger.info("Graph saved on shutdown.")


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Node Creation Functions                                       ║
# ╚══════════════════════════════════════════════════════════════════╝

def _add_node(label: str, name: str, **props: Any) -> str:
    """
    Add (or merge) a node with a given label.
    Node ID = ``label:name`` to guarantee uniqueness.
    """
    g = get_graph()
    node_id = f"{label}:{name}"
    g.add_node(node_id, label=label, name=name, **props)
    return node_id


def add_symptom(name: str, description: str = "",
                severity_indicators: list[str] | None = None) -> str:
    _add_node(
        "Symptom", name,
        description=description,
        severity_indicators=severity_indicators or [],
    )
    _save_graph()
    return name


def add_dosha(name: str, qualities: list[str] | None = None,
              sub_types: list[str] | None = None) -> str:
    _add_node(
        "Dosha", name,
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
) -> str:
    _add_node(
        "Herb", sanskrit_name,
        common_name=common_name,
        hindi_name=hindi_name,
        rasa=rasa,
        guna=guna,
        vipaka=vipaka,
        veerya=veerya,
        description=description,
    )
    _save_graph()
    return sanskrit_name


def add_condition(name: str, description: str = "",
                  risk_level: str = "medium") -> str:
    _add_node(
        "Condition", name,
        description=description,
        risk_level=risk_level,
    )
    _save_graph()
    return name


def add_season(name: str, sanskrit_name: str = "",
               months: list[str] | None = None,
               dominant_dosha: str = "") -> str:
    _add_node(
        "Season", name,
        sanskrit_name=sanskrit_name,
        months=months or [],
        dominant_dosha=dominant_dosha,
    )
    _save_graph()
    return name


def add_source(title: str, source_type: str = "classical",
               chapter: str = "", year: str = "",
               doi: str = "") -> str:
    _add_node(
        "Source", title,
        source_type=source_type,
        chapter=chapter,
        year=year,
        doi=doi,
    )
    _save_graph()
    return title


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Relationship Creation Functions                               ║
# ╚══════════════════════════════════════════════════════════════════╝

def _add_edge(from_label: str, from_name: str,
              to_label: str, to_name: str,
              rel_type: str) -> None:
    """Add a directed edge between two nodes (creates nodes if missing)."""
    g = get_graph()
    src = f"{from_label}:{from_name}"
    dst = f"{to_label}:{to_name}"
    # Ensure both endpoints exist
    if src not in g:
        _add_node(from_label, from_name)
    if dst not in g:
        _add_node(to_label, to_name)
    g.add_edge(src, dst, relationship=rel_type)


def link_symptom_to_dosha(symptom_name: str, dosha_name: str) -> None:
    _add_edge("Symptom", symptom_name, "Dosha", dosha_name, "INDICATES")
    _save_graph()


def link_dosha_to_herb(dosha_name: str, herb_name: str,
                       relationship_type: str = "PACIFIED_BY") -> None:
    _add_edge("Dosha", dosha_name, "Herb", herb_name, relationship_type)
    _save_graph()


def link_herb_to_contraindication(herb_name: str,
                                  condition_name: str) -> None:
    _add_edge("Herb", herb_name, "Condition", condition_name,
              "CONTRAINDICATED_FOR")
    _save_graph()


def link_herb_to_source(herb_name: str, source_title: str) -> None:
    _add_edge("Herb", herb_name, "Source", source_title, "CITED_IN")
    _save_graph()


def link_herb_to_season(herb_name: str, season_name: str,
                        relationship_type: str = "RECOMMENDED_IN") -> None:
    _add_edge("Herb", herb_name, "Season", season_name, relationship_type)
    _save_graph()


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Query Functions                                               ║
# ╚══════════════════════════════════════════════════════════════════╝

def query_dosha_from_symptoms(symptom_list: list[str]) -> list[dict]:
    """
    Given a list of symptoms, return doshas ranked by how many
    symptoms point to them.
    """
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
        [{"dosha": d, "symptom_count": c} for d, c in dosha_scores.items()],
        key=lambda x: x["symptom_count"],
        reverse=True,
    )


def query_herbs_for_dosha(dosha_name: str) -> list[dict]:
    """Return herbs that pacify a given dosha."""
    g = get_graph()
    src = f"Dosha:{dosha_name}"
    if src not in g:
        return []

    herbs = []
    for _, dst, data in g.edges(src, data=True):
        if dst.startswith("Herb:"):
            herbs.append({
                "herb": g.nodes[dst].get("name", dst.split(":", 1)[1]),
                "relationship": data.get("relationship", "PACIFIED_BY"),
                **{k: v for k, v in g.nodes[dst].items()
                   if k not in ("label", "name")},
            })
    return herbs


def query_contraindications(herb_name: str) -> list[dict]:
    """Return conditions for which an herb is contraindicated."""
    g = get_graph()
    src = f"Herb:{herb_name}"
    if src not in g:
        return []

    conditions = []
    for _, dst, data in g.edges(src, data=True):
        if (data.get("relationship") == "CONTRAINDICATED_FOR"
                and dst.startswith("Condition:")):
            conditions.append({
                "condition": g.nodes[dst].get("name", dst.split(":", 1)[1]),
                "risk_level": g.nodes[dst].get("risk_level", "medium"),
            })
    return conditions


def query_herb_sources(herb_name: str) -> list[dict]:
    """Return sources that cite a given herb."""
    g = get_graph()
    src = f"Herb:{herb_name}"
    if src not in g:
        return []

    sources = []
    for _, dst, data in g.edges(src, data=True):
        if data.get("relationship") == "CITED_IN" and dst.startswith("Source:"):
            node = g.nodes[dst]
            sources.append({
                "title": node.get("name", dst.split(":", 1)[1]),
                "source_type": node.get("source_type", "classical"),
                "chapter": node.get("chapter", ""),
                "year": node.get("year", ""),
                "doi": node.get("doi", ""),
            })
    return sources


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Graph Statistics                                              ║
# ╚══════════════════════════════════════════════════════════════════╝

def get_graph_stats() -> dict[str, Any]:
    """Return total nodes, total relationships, and counts per label."""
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
    """
    Return all Symptom node names in the knowledge graph.

    Used by SymptomExtractor for fuzzy matching.
    """
    g = get_graph()
    symptoms: list[str] = []
    for _, data in g.nodes(data=True):
        if data.get("label") == "Symptom":
            name = data.get("name")
            if isinstance(name, str) and name:
                symptoms.append(name)
    return sorted(set(symptoms))


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Seed Initial Data                                             ║
# ╚══════════════════════════════════════════════════════════════════╝

def seed_initial_data() -> dict[str, Any]:
    """
    Populate the graph with foundational Ayurvedic data.
    Only seeds if the graph is empty (idempotent).
    """
    g = get_graph()
    if g.number_of_nodes() > 0:
        logger.info("Graph already has %d nodes — skipping seed.", g.number_of_nodes())
        return {"status": "already_seeded", "nodes": g.number_of_nodes()}

    logger.info("Seeding knowledge graph …")

    # ── Doshas ───────────────────────────────────────────────────
    add_dosha("Vata",
              qualities=["dry", "light", "cold", "rough", "subtle", "mobile", "clear"],
              sub_types=["Prana", "Udana", "Samana", "Apana", "Vyana"])
    add_dosha("Pitta",
              qualities=["hot", "sharp", "light", "liquid", "spreading", "oily"],
              sub_types=["Pachaka", "Ranjaka", "Sadhaka", "Alochaka", "Bhrajaka"])
    add_dosha("Kapha",
              qualities=["heavy", "slow", "cool", "oily", "smooth", "dense", "soft", "stable"],
              sub_types=["Kledaka", "Avalambaka", "Bodhaka", "Tarpaka", "Shleshaka"])

    # ── Herbs ────────────────────────────────────────────────────
    herbs = [
        ("Ashwagandha", "Withania somnifera", "Ashwagandha",
         "Tikta, Katu, Madhura", "Laghu, Snigdha", "Madhura", "Ushna",
         "Adaptogenic herb for stress, strength, and vitality."),
        ("Brahmi", "Bacopa monnieri", "Brahmi",
         "Tikta, Kashaya, Madhura", "Laghu", "Madhura", "Sheeta",
         "Medhya Rasayana — enhances memory, cognition, and focus."),
        ("Triphala", "Three-fruit blend", "Triphala",
         "Pancharasa (all five except Lavana)", "Laghu, Ruksha", "Madhura", "Ushna",
         "Detoxifying blend of Amalaki, Bibhitaki, and Haritaki."),
        ("Turmeric", "Curcuma longa", "Haldi",
         "Tikta, Katu", "Laghu, Ruksha", "Katu", "Ushna",
         "Potent anti-inflammatory and blood-purifying herb."),
        ("Neem", "Azadirachta indica", "Neem",
         "Tikta, Kashaya", "Laghu, Ruksha", "Katu", "Sheeta",
         "Bitter herb for skin conditions and blood purification."),
        ("Tulsi", "Ocimum tenuiflorum", "Tulsi",
         "Katu, Tikta", "Laghu, Ruksha", "Katu", "Ushna",
         "Sacred adaptogen — respiratory health and immunity."),
        ("Shatavari", "Asparagus racemosus", "Shatavari",
         "Madhura, Tikta", "Guru, Snigdha", "Madhura", "Sheeta",
         "Premier female rejuvenative and reproductive tonic."),
        ("Guduchi", "Tinospora cordifolia", "Giloy",
         "Tikta, Kashaya", "Laghu", "Madhura", "Ushna",
         "Immunomodulator — fever, inflammation, liver support."),
        ("Amalaki", "Emblica officinalis", "Amla",
         "Pancharasa (predominantly Amla)", "Laghu, Ruksha", "Madhura", "Sheeta",
         "Highest natural source of Vitamin C; Rasayana."),
        ("Ginger", "Zingiber officinale", "Adrak",
         "Katu", "Laghu, Snigdha", "Madhura", "Ushna",
         "Universal medicine — kindles Agni (digestive fire)."),
    ]
    for (sn, cn, hn, rasa, guna, vipaka, veerya, desc) in herbs:
        add_herb(sn, cn, hn, rasa, guna, vipaka, veerya, desc)

    # ── Symptoms → Dosha mappings ────────────────────────────────
    vata_symptoms = ["Anxiety", "Insomnia", "Dry skin", "Constipation", "Joint pain"]
    pitta_symptoms = ["Acidity", "Skin rashes", "Excessive heat", "Anger", "Inflammation"]
    kapha_symptoms = ["Lethargy", "Weight gain", "Congestion", "Excessive mucus", "Sluggish digestion"]

    for s in vata_symptoms:
        add_symptom(s, description=f"Vata-related: {s.lower()}", severity_indicators=["mild", "moderate", "severe"])
        link_symptom_to_dosha(s, "Vata")
    for s in pitta_symptoms:
        add_symptom(s, description=f"Pitta-related: {s.lower()}", severity_indicators=["mild", "moderate", "severe"])
        link_symptom_to_dosha(s, "Pitta")
    for s in kapha_symptoms:
        add_symptom(s, description=f"Kapha-related: {s.lower()}", severity_indicators=["mild", "moderate", "severe"])
        link_symptom_to_dosha(s, "Kapha")

    # ── Dosha → Herb (PACIFIED_BY) ───────────────────────────────
    vata_herbs = ["Ashwagandha", "Shatavari", "Ginger", "Guduchi"]
    pitta_herbs = ["Brahmi", "Amalaki", "Neem", "Shatavari"]
    kapha_herbs = ["Triphala", "Turmeric", "Tulsi", "Ginger"]

    for h in vata_herbs:
        link_dosha_to_herb("Vata", h, "PACIFIED_BY")
    for h in pitta_herbs:
        link_dosha_to_herb("Pitta", h, "PACIFIED_BY")
    for h in kapha_herbs:
        link_dosha_to_herb("Kapha", h, "PACIFIED_BY")

    # ── Contraindications ────────────────────────────────────────
    conditions_list = [
        ("Pregnancy", "Pregnancy or breastfeeding", "high"),
        ("Diabetes (on medication)", "Currently taking diabetic medication", "high"),
        ("Thyroid disorder", "Hypo/hyperthyroidism under treatment", "medium"),
        ("Autoimmune condition", "Active autoimmune disease", "high"),
        ("Bleeding disorder", "Hemophilia or anticoagulant therapy", "high"),
        ("Low blood pressure", "Chronic hypotension", "medium"),
        ("Gallstones", "Active gallstone condition", "medium"),
        ("Kidney disease", "Chronic kidney disease", "high"),
        ("Liver disease", "Active hepatic condition", "high"),
        ("Surgery (recent)", "Within 2 weeks of surgery", "high"),
    ]
    for (cn, desc, risk) in conditions_list:
        add_condition(cn, desc, risk)

    contraindications = {
        "Ashwagandha": ["Pregnancy", "Thyroid disorder", "Autoimmune condition"],
        "Brahmi": ["Pregnancy", "Low blood pressure"],
        "Triphala": ["Pregnancy", "Diabetes (on medication)"],
        "Turmeric": ["Gallstones", "Bleeding disorder", "Surgery (recent)"],
        "Neem": ["Pregnancy", "Diabetes (on medication)", "Autoimmune condition"],
        "Tulsi": ["Pregnancy", "Bleeding disorder", "Surgery (recent)"],
        "Shatavari": ["Kidney disease", "Pregnancy"],
        "Guduchi": ["Autoimmune condition", "Diabetes (on medication)", "Surgery (recent)"],
        "Amalaki": ["Diabetes (on medication)"],
        "Ginger": ["Gallstones", "Bleeding disorder"],
    }
    for herb, conds in contraindications.items():
        for cond in conds:
            link_herb_to_contraindication(herb, cond)

    # ── Seasons (Ritucharya) ─────────────────────────────────────
    seasons = [
        ("Shishira", "Shishira", ["January", "February"], "Kapha"),
        ("Vasanta", "Vasanta", ["March", "April"], "Kapha"),
        ("Grishma", "Grishma", ["May", "June"], "Vata"),
        ("Varsha", "Varsha", ["July", "August"], "Vata"),
        ("Sharad", "Sharad", ["September", "October"], "Pitta"),
        ("Hemanta", "Hemanta", ["November", "December"], "Kapha"),
    ]
    for (name, sname, months, dosha) in seasons:
        add_season(name, sname, months, dosha)

    # ── Sources ──────────────────────────────────────────────────
    sources = [
        ("Charaka Samhita", "classical", "Multiple", "~200 BCE"),
        ("Sushruta Samhita", "classical", "Multiple", "~600 BCE"),
        ("Ashtanga Hridayam", "classical", "Multiple", "~700 CE"),
        ("Bhavaprakasha Nighantu", "classical", "Multiple", "~1500 CE"),
    ]
    for (title, stype, ch, yr) in sources:
        add_source(title, stype, ch, yr)

    # Link all herbs to all classical sources
    for (sn, *_) in herbs:
        for (title, *_) in sources:
            link_herb_to_source(sn, title)

    stats = get_graph_stats()
    logger.info(
        "Seed complete: %d nodes, %d edges",
        stats["total_nodes"], stats["total_relationships"],
    )
    # ── Additional Symptoms → Dosha mappings (Bug 2) ──────────────────
    additional_symptoms = [
        ("Kidney Stones", ["Kapha", "Vata"]),
        ("Urinary Pain", ["Pitta"]),
        ("Urinary Issues", ["Kapha"]),
        ("Burning Urination", ["Pitta"]),
        ("Acne", ["Pitta"]),
        ("Eczema", ["Pitta"]),
        ("Psoriasis", ["Pitta"]),
        ("Hair Loss", ["Pitta"]),
        ("Dandruff", ["Kapha"]),
        ("Bloating", ["Vata"]),
        ("Gas", ["Vata"]),
        ("Acid Reflux", ["Pitta"]),
        ("Heartburn", ["Pitta"]),
        ("Poor Appetite", ["Kapha"]),
        ("Poor Memory", ["Vata"]),
        ("Brain Fog", ["Kapha"]),
        ("Depression", ["Kapha"]),
        ("Mood Swings", ["Pitta"]),
        ("Joint Pain", ["Vata"]),
        ("Arthritis", ["Vata"]),
        ("Fatigue", ["Kapha"]),
        ("Weight Gain", ["Kapha"]),
        ("Fever", ["Pitta"]),
        ("Cough", ["Kapha"]),
    ]
    for s_name, d_list in additional_symptoms:
        add_symptom(s_name, description=f"Symptom: {s_name}")
        for d_name in d_list:
            link_symptom_to_dosha(s_name, d_name)

    # ── New Herbs and Dosha Pacification (Bug 2) ──────────────────
    new_herbs_data = [
        ("Brahmi", "Vata"),
        ("Neem", "Pitta"),
        ("Manjistha", "Pitta"),
        ("Triphala", "Kapha"),
        ("Trikatu", "Kapha"),
        ("Licorice", "Pitta"),
        ("Tulsi", "Kapha"),
        ("Amla", "Pitta"),
        ("Cinnamon", "Kapha"),
        ("Gokshura", "Kapha"),
        ("Punarnava", "Kapha"),
        ("Varuna", "Kapha"),
        ("Fenugreek", "Kapha"),
        ("Moringa", "Kapha"),
    ]
    for h_name, d_name in new_herbs_data:
        # Check if herb already exists (from initial herbs list)
        # Using a simple check for Herb:name in g
        h_id = f"Herb:{h_name}"
        if h_id not in g:
            add_herb(h_name, description=f"Herb: {h_name}")
        link_dosha_to_herb(d_name, h_name, "PACIFIED_BY")

    # Extra Vata connectivity for Gokshura as per Test 1 requirement
    link_dosha_to_herb("Vata", "Gokshura", "PACIFIED_BY")

    # ── Herb Sources (Bug 2) ──────────────────────────────────
    herb_source_map = {
        "Charaka Samhita": ["Brahmi", "Triphala", "Tulsi", "Amla", "Gokshura"],
        "Sushruta Samhita": ["Neem", "Manjistha", "Licorice", "Punarnava"],
        "Bhavaprakasha Nighantu": ["Brahmi", "Neem", "Amla", "Cinnamon"],
        "Ashtanga Hridayam": ["Brahmi", "Trikatu", "Triphala"]
    }
    for source, herb_list in herb_source_map.items():
        for h_name in herb_list:
            link_herb_to_source(h_name, source)

    # ── Additional Contraindications (Bug 2) ──────────────────
    # Brahmi: Pregnancy
    # Neem: Pregnancy, Low Blood Sugar
    # Trikatu: Acid Reflux, Ulcers
    new_contra = {
        "Brahmi": ["Pregnancy"],
        "Neem": ["Pregnancy", "Low Blood Sugar"],
        "Trikatu": ["Acid Reflux", "Ulcers"],
    }
    for h_name, cond_list in new_contra.items():
        for c_name in cond_list:
            if f"Condition:{c_name}" not in g:
                add_condition(c_name, description=f"Condition: {c_name}")
            link_herb_to_contraindication(h_name, c_name)
    # ── Modern Research Paper Sources ──────────────────────────
    modern_research_sources = [
        # (title, herb_to_link, chapter/study_focus, year, doi)
        ("Ashwagandha - Arthritis Study", "Ashwagandha", "Arthritis treatment efficacy", "2015", ""),
        ("Ashwagandha - Human Volunteers Trial", "Ashwagandha", "Safety and efficacy in human volunteers", "2012", ""),
        ("Ashwagandha & Punarnava Synergy", "Ashwagandha", "Synergistic effects with Punarnava", "2018", ""),
        ("Ashwagandha - Sleep Quality", "Ashwagandha", "Sleep quality improvement", "2019", "10.1371/journal.pone.0257843"),
        ("Ashwagandha - Anxiety Reduction", "Ashwagandha", "Anxiolytic properties", "2014", ""),
        ("Brahmi - ADHD Study", "Brahmi", "ADHD symptom management", "2014", ""),
        ("Brahmi - Cognitive Enhancement", "Brahmi", "Cognitive function improvement", "2016", ""),
        ("Brahmi - Memory in Boys", "Brahmi", "Memory enhancement in school-age boys", "2011", ""),
        ("Brahmi - Memory Formation", "Brahmi", "Neural memory formation pathways", "2013", ""),
        ("Gokshura - Basic Pharmacology", "Gokshura", "Basic pharmacological profile", "2017", ""),
        ("Gokshura - Diuretic Properties", "Gokshura", "Diuretic and renal effects", "2015", ""),
        ("Guduchi - Various Applications", "Guduchi", "Multiple therapeutic applications", "2019", ""),
        ("Guduchi - Basic Pharmacology", "Guduchi", "Pharmacological review", "2017", ""),
        ("Guduchi - COVID-19 Potential", "Guduchi", "Immunomodulation for COVID-19", "2020", ""),
        ("Neem - Skin Conditions", "Neem", "Dermatological applications", "2015", ""),
        ("Neem - Scalp & Skin Care", "Neem", "Scalp and skin treatment", "2018", ""),
        ("Punarnava - Various Applications", "Punarnava", "Multiple therapeutic uses", "2016", ""),
        ("Shatavari - General Study", "Shatavari", "Pharmacological overview", "2018", ""),
        ("Shatavari - Reproductive Health", "Shatavari", "Female reproductive health", "2016", ""),
        ("Shatavari - PCOS Study", "Shatavari", "PCOS management efficacy", "2019", ""),
        ("Triphala - Gastrointestinal", "Triphala", "Gastrointestinal health", "2017", ""),
        ("Triphala - Therapeutic Uses", "Triphala", "Comprehensive therapeutic review", "2012", ""),
        ("Tulsi - Anticancer Properties", "Tulsi", "Anticancer potential", "2013", ""),
        ("Tulsi - Various Applications", "Tulsi", "Multiple health benefits", "2014", ""),
        ("Turmeric - Various Properties", "Turmeric", "Comprehensive curcumin review", "2017", ""),
        ("Turmeric - Arthritis Treatment", "Turmeric", "Anti-arthritic efficacy", "2016", ""),
        ("Turmeric - Anti-inflammatory", "Turmeric", "Anti-inflammatory mechanisms", "2015", ""),
    ]
    for title, herb, chapter, year, doi in modern_research_sources:
        add_source(title, source_type="modern", chapter=chapter, year=year, doi=doi)
        link_herb_to_source(herb, title)
    # Also link Punarnava to Ashwagandha-Punarnava synergy study
    link_herb_to_source("Punarnava", "Ashwagandha & Punarnava Synergy")

    _save_graph()
    stats = get_graph_stats()
    logger.info(
        "Final graph: %d nodes, %d edges (with modern sources)",
        stats["total_nodes"], stats["total_relationships"],
    )

    return {"status": "seeded", **stats}


  