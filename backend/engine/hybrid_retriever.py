"""
Ayurvedic Intelligence System — Hybrid Retriever
─────────────────────────────────────────────────
Combines NetworkX knowledge-graph traversal with FAISS
semantic search to produce merged, ranked recommendations.

Updated Scoring Logic:

* Scores are computed using weighted fusion:
  final_score = 0.3 × graph_score + 0.7 × semantic_score

* Hybrid Boost:
  If a herb is supported by BOTH graph and semantic sources:
  boost = 0.1 × min(graph_score, semantic_score)
  final_score += boost

* All scores are normalized to range [0, 1]

* Missing sources default to 0:
  (graph-only or semantic-only herbs are handled correctly)

* Final ranking is performed AFTER score fusion

Query-type detection adjusts retrieval weights (NOT final scoring):

* "factual"      → graph emphasized during retrieval
* "explanatory"  → semantic emphasized during retrieval

Notes:

* Graph scores are derived from symptom–dosha–herb relationships
* Semantic scores are derived from FAISS similarity across research data
* Hybrid results are considered more reliable due to multi-source agreement
  """


from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

from engine.graph_store import (
    get_graph,
    get_all_symptoms,
    query_dosha_from_symptoms,
    query_herbs_for_dosha,
    query_contraindications,
    query_herb_sources,
)
from engine.paper_repository import load_taxonomy
from engine.symptom_normalizer import augment_query_with_symptoms
from engine.vector_store import get_vector_store, SearchResult

logger = logging.getLogger(__name__)


def _normalise_lookup_text(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", str(text or "").lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return f" {cleaned} " if cleaned else " "


def _build_herb_alias_map() -> dict[str, str]:
    alias_map: dict[str, str] = {}
    taxonomy = load_taxonomy()
    for herb in taxonomy.get("herbs", []):
        canonical = str(herb.get("name", "")).strip()
        if not canonical:
            continue
        raw_aliases = {
            canonical,
            str(herb.get("common_name", "")).strip(),
            str(herb.get("hindi_name", "")).strip(),
            *(str(alias).strip() for alias in (herb.get("aliases", []) or [])),
        }
        for alias in raw_aliases:
            if not alias:
                continue
            alias_key = _normalise_lookup_text(alias).strip()
            if alias_key:
                alias_map[alias_key] = canonical
    return alias_map


HERB_ALIAS_MAP = _build_herb_alias_map()


def _aggregate_semantic_score(scores: list[float]) -> float:
    if not scores:
        return 0.0

    ranked_scores = sorted(
        (max(0.0, min(1.0, score)) for score in scores),
        reverse=True,
    )
    base_score = ranked_scores[0]
    support_bonus = min(0.18, 0.06 * max(len(ranked_scores) - 1, 0))
    return round(min(1.0, base_score + support_bonus), 4)


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Result Data Structures                                        ║
# ╚══════════════════════════════════════════════════════════════════╝

@dataclass
class HerbRecommendation:
    """A single herb recommendation with score and provenance."""
    herb_name: str
    score: float
    source: str                     # "graph" | "semantic" | "both"
    description: str = ""
    properties: dict[str, str] = field(default_factory=dict)
    relationship_path: list[str] = field(default_factory=list)
    contraindications: list[dict[str, str]] = field(default_factory=list)
    sources: list[dict[str, str]] = field(default_factory=list)
    graph_score: float = 0.0
    semantic_score: float = 0.0
    hybrid_boost: float = 0.0
    final_score: float = 0.0


@dataclass
class MatchedDosha:
    """A dosha identified via graph traversal."""
    dosha: str
    symptom_count: int
    matched_symptoms: list[str] = field(default_factory=list)


@dataclass
class SupportingChunk:
    """A text chunk from semantic search."""
    chunk_id: str
    text: str
    score: float
    source_title: str = ""
    source_type: str = ""
    category: str = ""


@dataclass
class GraphResults:
    """Output from graph_search()."""
    matched_doshas: list[MatchedDosha]
    recommended_herbs: list[HerbRecommendation]
    total_paths: int


@dataclass
class SemanticResults:
    """Output from semantic_search()."""
    supporting_chunks: list[SupportingChunk]
    average_score: float


@dataclass
class HybridResults:
    """Merged output from hybrid_search()."""
    recommended_herbs: list[HerbRecommendation]
    matched_doshas: list[MatchedDosha]
    supporting_chunks: list[SupportingChunk]
    graph_confidence: float         # 0–1 based on # of graph paths
    semantic_confidence: float      # average FAISS similarity
    retrieval_source: str           # "graph" | "semantic" | "hybrid"
    query_type: str                 # "factual" | "explanatory"
    weights_used: dict[str, float] = field(default_factory=dict)


# ╔══════════════════════════════════════════════════════════════════╗
# ║  HybridRetriever                                               ║
# ╚══════════════════════════════════════════════════════════════════╝

class HybridRetriever:
    """
    Combines NetworkX graph traversal with FAISS semantic search.

    Usage::

        r = HybridRetriever()
        result = r.hybrid_search(
            symptoms=["Anxiety", "Insomnia"],
            query="what herbs help with stress and sleep",
        )
    """

    # ── Query-type detection ─────────────────────────────────────

    FACTUAL_PATTERNS: list[str] = [
        r"\bwhat\s+herb",
        r"\bwhich\s+herb",
        r"\bis\b.*\bsafe\b",
        r"\bcontraindic",
        r"\bside\s*effect",
        r"\bcan\s+i\s+take",
        r"\bshould\s+i",
        r"\bdosage",
        r"\bdose",
        r"\bfor\s+\w+\s+dosha",
        r"\bhelp\s+with",
        r"\bremedy\b",
        r"\btreat\b",
        r"\bcure\b",
    ]

    EXPLANATORY_PATTERNS: list[str] = [
        r"\bexplain\b",
        r"\bdescribe\b",
        r"\bhow\s+does",
        r"\bwhy\s+does",
        r"\bmechanism",
        r"\bpharmacolog",
        r"\bhistory\s+of",
        r"\btradition",
        r"\bphilosoph",
        r"\bprinciple",
        r"\btheory\b",
        r"\bwhat\s+is\s+the\s+role",
    ]

    @classmethod
    def query_type_detection(cls, query: str) -> str:
        """
        Classify a query as 'factual' or 'explanatory'.

        - Factual: "what herb helps with X", "is X safe"
          → graph weighted (0.7 graph / 0.3 semantic)
        - Explanatory: "explain how X works", "describe X"
          → semantic weighted (0.3 graph / 0.7 semantic)
        """
        lower = query.lower()

        factual_hits = sum(
            1 for p in cls.FACTUAL_PATTERNS if re.search(p, lower)
        )
        explanatory_hits = sum(
            1 for p in cls.EXPLANATORY_PATTERNS if re.search(p, lower)
        )

        if explanatory_hits > factual_hits:
            return "explanatory"
        return "factual"

    # ── Graph Search ─────────────────────────────────────────────

    @staticmethod
    def graph_search(query_symptoms: list[str]) -> GraphResults:
        """
        Traverse the NetworkX graph from symptoms through doshas
        to herbs, collecting contraindications and sources.

        Path:
          Symptom --INDICATES--> Dosha --PACIFIED_BY--> Herb
          Herb --CONTRAINDICATED_FOR--> Condition
          Herb --CITED_IN--> Source
        """
        g = get_graph()
        if g.number_of_nodes() == 0:
            return GraphResults(
                matched_doshas=[], recommended_herbs=[], total_paths=0
            )

        symptom_lookup = {
            symptom_name.strip().lower(): symptom_name
            for symptom_name in get_all_symptoms()
        }
        normalised = [
            symptom_lookup.get(s.strip().lower(), s.strip())
            for s in query_symptoms
            if str(s).strip()
        ]

        # ── Step 1: Symptoms → Doshas ──
        dosha_results = query_dosha_from_symptoms(normalised)
        matched_doshas: list[MatchedDosha] = []
        symptom_to_dosha: dict[str, list[str]] = {}

        for dr in dosha_results:
            dosha_name = dr["dosha"]
            # Find which symptoms mapped to this dosha
            matching = []
            for s in normalised:
                src_id = f"Symptom:{s}"
                if src_id in g:
                    for _, dst, data in g.edges(src_id, data=True):
                        if (data.get("relationship") == "INDICATES"
                                and dst == f"Dosha:{dosha_name}"):
                            matching.append(s)
            matched_doshas.append(
                MatchedDosha(
                    dosha=dosha_name,
                    symptom_count=dr["symptom_count"],
                    matched_symptoms=matching,
                )
            )

        # ── Step 2: Doshas → Herbs ──
        herb_map: dict[str, HerbRecommendation] = {}
        total_paths = 0

        for md in matched_doshas:
            herbs = query_herbs_for_dosha(md.dosha)
            for h in herbs:
                herb_name = h["herb"]
                total_paths += 1

                path = [
                    f"Symptom({', '.join(md.matched_symptoms)})",
                    f"--INDICATES-->",
                    f"Dosha({md.dosha})",
                    f"--PACIFIED_BY-->",
                    f"Herb({herb_name})",
                ]

                if herb_name not in herb_map:
                    # Fetch contraindications and sources for this herb
                    contras = query_contraindications(herb_name)
                    srcs = query_herb_sources(herb_name)

                    herb_map[herb_name] = HerbRecommendation(
                        herb_name=herb_name,
                        score=0.0,  # will be computed in hybrid_search
                        source="graph",
                        description=h.get("description", ""),
                        properties={
                            k: v for k, v in h.items()
                            if k not in ("herb", "relationship", "description")
                            and (
                                (isinstance(v, str) and v)
                                or (isinstance(v, list) and v)
                            )
                        },
                        relationship_path=path,
                        contraindications=contras,
                        sources=srcs,
                    )
                else:
                    # Already seen — add the new relationship path
                    herb_map[herb_name].relationship_path.extend(path)

        # ── Compute graph scores ──
        # Score = dosha support plus direct herb↔symptom mentions when available.
        max_doshas = max(len(matched_doshas), 1)
        for herb_name, rec in herb_map.items():
            dosha_count = 0
            for md in matched_doshas:
                herbs_for_d = query_herbs_for_dosha(md.dosha)
                if any(h["herb"] == herb_name for h in herbs_for_d):
                    dosha_count += 1
            mention_count = 0
            herb_node = f"Herb:{herb_name}"
            for symptom_name in normalised:
                symptom_node = f"Symptom:{symptom_name}"
                edge_data = g.get_edge_data(herb_node, symptom_node, default={})
                if edge_data and edge_data.get("relationship") == "MENTIONS":
                    mention_count += 1
            dosha_support = dosha_count / max_doshas
            mention_support = mention_count / max(len(normalised), 1)
            rec.properties["graph_direct_mentions"] = mention_count
            rec.score = round((0.30 * dosha_support) + (0.40 * mention_support), 4)

        ranked_herbs = sorted(
            herb_map.values(), key=lambda r: r.score, reverse=True
        )

        return GraphResults(
            matched_doshas=matched_doshas,
            recommended_herbs=ranked_herbs,
            total_paths=total_paths,
        )

    # ── Semantic Search ──────────────────────────────────────────

    @staticmethod
    def semantic_search(
        query: str,
        top_k: int = 8,
    ) -> SemanticResults:
        """
        Embed query and search the FAISS vector store.
        Handles empty index gracefully.
        """
        store = get_vector_store()

        if store.size == 0:
            return SemanticResults(supporting_chunks=[], average_score=0.0)

        results: list[SearchResult] = store.search(
            query=query, top_k=top_k
        )

        chunks = [
            SupportingChunk(
                chunk_id=r.chunk_id,
                text=r.text,
                score=round(r.score, 4),
                source_title=r.metadata.source_title,
                source_type=r.metadata.source_type,
                category=r.metadata.category,
            )
            for r in results
        ]

        avg_score = (
            sum(c.score for c in chunks) / len(chunks)
            if chunks else 0.0
        )

        return SemanticResults(
            supporting_chunks=chunks,
            average_score=round(avg_score, 4),
        )

    def hybrid_search(
        self,
        symptoms: list[str],
        query: str,
        top_k: int = 8,
    ) -> HybridResults:

        # ── Detect query type and set weights ──
        qtype = self.query_type_detection(query)
        if qtype == "factual":
            graph_weight, semantic_weight = 0.7, 0.3
        else:
            graph_weight, semantic_weight = 0.3, 0.7

        semantic_query = augment_query_with_symptoms(query, symptoms)
        semantic_pool_k = max(top_k * 4, 16)

        # ── Run both searches ──
        graph_res = self.graph_search(symptoms)
        semantic_res = self.semantic_search(semantic_query, top_k=semantic_pool_k)

        has_graph = bool(graph_res.recommended_herbs)
        has_semantic = bool(semantic_res.supporting_chunks)

        # ── Determine retrieval source ──
        if has_graph and has_semantic:
            retrieval_source = "hybrid"
        elif has_graph:
            retrieval_source = "graph"
        elif has_semantic:
            retrieval_source = "semantic"
        else:
            retrieval_source = "hybrid"

        # ─────────────────────────────────────────────
        # ✅ NEW: Extract semantic herbs WITH SCORES
        # ─────────────────────────────────────────────
        semantic_herb_matches: dict[str, list[float]] = {}

        for chunk in semantic_res.supporting_chunks:
            searchable_text = _normalise_lookup_text(
                f"{chunk.text} {chunk.source_title} {chunk.source_type} {chunk.category}"
            )
            chunk_score = max(0.0, min(1.0, chunk.score))

            for herb_alias, canonical_name in HERB_ALIAS_MAP.items():
                if f" {herb_alias} " not in searchable_text:
                    continue
                semantic_herb_matches.setdefault(canonical_name, []).append(chunk_score)

        semantic_herb_scores = {
            herb_name: _aggregate_semantic_score(scores)
            for herb_name, scores in semantic_herb_matches.items()
        }

        # ─────────────────────────────────────────────
        # ✅ NEW: Merge + unified scoring
        # ─────────────────────────────────────────────
        herb_scores: dict[str, HerbRecommendation] = {}
        raw_graph_scores: dict[str, float] = {}
        raw_graph_direct_mentions: dict[str, bool] = {}

        # Graph herbs
        for rec in graph_res.recommended_herbs:
            g_score = max(0.0, min(1.0, rec.score))
            raw_graph_scores[rec.herb_name] = g_score
            raw_graph_direct_mentions[rec.herb_name] = bool(
                (rec.properties or {}).get("graph_direct_mentions", 0)
            )

            herb_scores[rec.herb_name] = HerbRecommendation(
                herb_name=rec.herb_name,
                score=0.0,
                source="graph",
                description=rec.description,
                properties=rec.properties,
                relationship_path=rec.relationship_path,
                contraindications=rec.contraindications,
                sources=rec.sources,
            )

        # Add semantic-only herbs
        for herb_name in semantic_herb_scores:
            if herb_name not in herb_scores:
                herb_scores[herb_name] = HerbRecommendation(
                    herb_name=herb_name,
                    score=0.0,
                    source="semantic",
                )

        # ─────────────────────────────────────────────
        # ✅ FINAL SCORING (FIXED)
        # ─────────────────────────────────────────────
        for herb_name, rec in herb_scores.items():
            g_score = raw_graph_scores.get(herb_name, 0.0)
            f_score = semantic_herb_scores.get(herb_name, 0.0)
            has_graph_score = herb_name in raw_graph_scores
            has_semantic_score = herb_name in semantic_herb_scores

            if has_graph_score and has_semantic_score:
                if raw_graph_direct_mentions.get(herb_name, False):
                    local_graph_weight, local_semantic_weight = graph_weight, semantic_weight
                else:
                    local_graph_weight, local_semantic_weight = 0.3, 0.7
                base_score = (local_graph_weight * g_score) + (local_semantic_weight * f_score)
            elif has_graph_score:
                base_score = g_score
            elif has_semantic_score:
                base_score = f_score
            else:
                base_score = 0.0

            boost = 0.0
            if has_graph_score and has_semantic_score:
                boost = 0.1 * min(g_score, f_score)
                rec.source = "both"

            # Final score
            final_score = min(1.0, base_score + boost)

            # Store breakdown
            rec.graph_score = round(g_score, 4)
            rec.semantic_score = round(f_score, 4)
            rec.hybrid_boost = round(boost, 4)
            rec.final_score = round(final_score, 4)

            rec.score = rec.final_score

        # Sort AFTER scoring
        ranked_herbs = sorted(
            herb_scores.values(),
            key=lambda r: r.score,
            reverse=True
        )[:top_k]

        # ── Graph confidence ──
        graph_symptom_lookup = {
            symptom_name.strip().lower(): symptom_name
            for symptom_name in get_all_symptoms()
        }
        normalised_symptoms = [
            graph_symptom_lookup.get(s.strip().lower(), s.strip())
            for s in symptoms
            if str(s).strip()
        ]
        matched_count = sum(
            1 for md in graph_res.matched_doshas
            for s in md.matched_symptoms
            if s in normalised_symptoms
        )
        graph_confidence = round(
            matched_count / max(len(normalised_symptoms), 1), 4
        )

        return HybridResults(
            recommended_herbs=ranked_herbs,
            matched_doshas=graph_res.matched_doshas,
            supporting_chunks=semantic_res.supporting_chunks[:top_k],
            graph_confidence=graph_confidence,
            semantic_confidence=semantic_res.average_score,
            retrieval_source=retrieval_source,
            query_type=qtype,
            weights_used={
                "graph_weight": graph_weight,
                "semantic_weight": semantic_weight,
            },
        )


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Module-Level Singleton                                        ║
# ╚══════════════════════════════════════════════════════════════════╝

_retriever: HybridRetriever | None = None


def get_retriever() -> HybridRetriever:
    """Return the singleton HybridRetriever instance."""
    global _retriever
    if _retriever is None:
        _retriever = HybridRetriever()
    return _retriever
