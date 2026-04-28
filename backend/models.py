"""
Ayurvedic Intelligence System — Pydantic Schemas
─────────────────────────────────────────────────
Every request / response body exchanged over the API is typed here.
Schemas enforce validation and auto-generate the OpenAPI docs.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Shared / Domain enums                                         ║
# ╚══════════════════════════════════════════════════════════════════╝

class Dosha(str, Enum):
    """Three fundamental bio-energies in Ayurveda."""
    VATA = "vata"
    PITTA = "pitta"
    KAPHA = "kapha"


class SourceType(str, Enum):
    """Distinguishes classical texts from modern research."""
    CLASSICAL = "classical"          # Charaka, Sushruta, Ashtanga Hridayam
    MODERN_RESEARCH = "modern"       # PubMed / clinical trials


class ConfidenceLevel(str, Enum):
    """How strongly the evidence supports a recommendation."""
    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Prakriti Assessment                                           ║
# ╚══════════════════════════════════════════════════════════════════╝

class PrakritiAnswer(BaseModel):
    """A single answer in the Prakriti questionnaire."""
    question_id: str = Field(..., examples=["q1"])
    selected_option: str = Field(..., examples=["a"])


class PrakritiRequest(BaseModel):
    """POST /assess-prakriti — body."""
    answers: list[PrakritiAnswer] = Field(
        ...,
        min_length=1,
        description="List of question-answer pairs from the assessment form",
    )


class DoshaScore(BaseModel):
    """Normalised dosha scores (should sum to ~1.0)."""
    vata: float = Field(..., ge=0, le=1, examples=[0.5])
    pitta: float = Field(..., ge=0, le=1, examples=[0.3])
    kapha: float = Field(..., ge=0, le=1, examples=[0.2])


class PrakritiResponse(BaseModel):
    """POST /assess-prakriti — legacy response (kept for compatibility)."""
    dominant_dosha: Dosha
    dosha_scores: DoshaScore
    description: str = Field(
        ...,
        description="Human-readable explanation of the prakriti result",
    )


class PrakritiOption(BaseModel):
    """Single selectable option within a Prakriti question."""
    option_id: str = Field(..., examples=["a"])
    text: str
    dosha_weight: dict[str, float] = Field(
        ...,
        description="Relative contribution of this option to each dosha",
        examples=[{"vata": 1.0, "pitta": 0.0, "kapha": 0.0}],
    )


class PrakritiQuestion(BaseModel):
    """Question used in the Prakriti assessment."""
    question_id: str = Field(..., examples=["q1"])
    question_text: str
    category: str = Field(..., examples=["digestion"])
    options: list[PrakritiOption]


class PrakritiResult(BaseModel):
    """
    Rich Prakriti assessment result, used by the scoring engine.
    """
    prakriti_type: str = Field(
        ...,
        description="Constitution type: Vata, Pitta, Kapha, dual (e.g. Vata-Pitta) or Tridosha",
    )
    dosha_scores: dict[str, int] = Field(
        ...,
        description="Dosha scores as integer percentages {'vata': 45, 'pitta': 35, 'kapha': 20}",
    )
    primary_dosha: str
    secondary_dosha: Optional[str] = None
    constitution_description: str
    key_characteristics: list[str]
    dietary_tendencies: list[str]
    health_tendencies: list[str]
    questions_answered: int = Field(
        ...,
        description="Number of questions actually answered in this assessment",
    )


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Source Citation                                                ║
# ╚══════════════════════════════════════════════════════════════════╝

class SourceCitation(BaseModel):
    """A traceable evidence citation attached to every recommendation."""
    source_type: SourceType
    text_name: str = Field(
        ...,
        description="e.g. 'Charaka Samhita' or 'PubMed PMID:12345678'",
    )
    chapter_or_id: Optional[str] = Field(
        None,
        description="Chapter/section for classical; PMID for modern",
    )
    relevant_passage: str = Field(
        ...,
        description="The exact supporting passage or abstract excerpt",
    )


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Graph Relationship Trace                                      ║
# ╚══════════════════════════════════════════════════════════════════╝

class GraphRelationship(BaseModel):
    """
    Records which knowledge-graph edge triggered a recommendation.
    Example:  (Ashwagandha) -[TREATS]-> (Insomnia)
    """
    source_node: str = Field(..., examples=["Ashwagandha"])
    relationship: str = Field(..., examples=["TREATS"])
    target_node: str = Field(..., examples=["Insomnia"])


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Recommendation Engine                                         ║
# ╚══════════════════════════════════════════════════════════════════╝

class RecommendRequest(BaseModel):
    """POST /recommend — body."""
    symptoms: list[str] = Field(
        ...,
        min_length=1,
        examples=[["headache", "fatigue"]],
        description="Natural-language symptom list",
    )
    dosha_profile: Optional[DoshaScore] = Field(
        None,
        description="Optional pre-assessed dosha profile from /assess-prakriti",
    )
    language: str = Field(
        default="en",
        description="ISO-639-1 language code of the query",
    )


class Recommendation(BaseModel):
    """A single herb / remedy recommendation."""
    name: str = Field(..., examples=["Ashwagandha"])
    category: str = Field(..., examples=["herb"])
    reason: str = Field(
        ...,
        description="Why this recommendation was made",
    )
    graph_relationship: GraphRelationship
    citations: list[SourceCitation]
    confidence: ConfidenceLevel
    contraindications: list[str] = Field(
        default_factory=list,
        description="Known contraindications or warnings",
    )


class RecommendResponse(BaseModel):
    """POST /recommend — response."""
    detected_dosha_imbalance: Optional[Dosha] = None
    recommendations: list[Recommendation]
    reasoning_summary: str = Field(
        ...,
        description="High-level explanation of the reasoning chain",
    )


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Herb Search                                                   ║
# ╚══════════════════════════════════════════════════════════════════╝

class HerbDetail(BaseModel):
    """GET /herb/{name} — response."""
    name: str
    sanskrit_name: Optional[str] = None
    latin_name: Optional[str] = None
    category: str = Field(..., examples=["Adaptogen"])
    properties: list[str] = Field(
        default_factory=list,
        description="Rasa, Guna, Virya, Vipaka attributes",
    )
    dosha_effect: dict[str, str] = Field(
        default_factory=dict,
        description="Effect on each dosha, e.g. {'vata': 'reduces', 'pitta': 'neutral'}",
    )
    uses: list[str] = Field(default_factory=list)
    contraindications: list[str] = Field(default_factory=list)
    citations: list[SourceCitation] = Field(default_factory=list)


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Diet & Lifestyle                                              ║
# ╚══════════════════════════════════════════════════════════════════╝

class DietLifestyleRequest(BaseModel):
    """POST /diet-lifestyle — body."""
    dosha_imbalance: Dosha
    symptoms: list[str] = Field(default_factory=list)
    season: Optional[str] = Field(
        None,
        examples=["winter"],
        description="Current season for seasonal adjustments",
    )


class DietItem(BaseModel):
    """A single dietary recommendation."""
    food: str
    action: str = Field(..., examples=["favor", "avoid"])
    reason: str
    citation: Optional[SourceCitation] = None


class LifestyleItem(BaseModel):
    """A single lifestyle / routine recommendation."""
    practice: str
    timing: Optional[str] = Field(None, examples=["morning"])
    reason: str
    citation: Optional[SourceCitation] = None


class DietLifestyleResponse(BaseModel):
    """POST /diet-lifestyle — response."""
    dosha_imbalance: Dosha
    diet_recommendations: list[DietItem]
    lifestyle_recommendations: list[LifestyleItem]
    seasonal_notes: Optional[str] = None


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Translation / Multilingual Support                            ║
# ╚══════════════════════════════════════════════════════════════════╝

class TranslateRequest(BaseModel):
    """POST /translate-query — body."""
    query: str = Field(..., description="User query in any supported language")
    source_language: Optional[str] = Field(
        None,
        description="ISO-639-1 code; auto-detected if omitted",
    )


class TranslateResponse(BaseModel):
    """POST /translate-query — response."""
    original_query: str
    detected_language: str
    translated_query: str = Field(
        ...,
        description="Query translated to English for downstream processing",
    )


class TranslationRequest(BaseModel):
    """POST /translate-query — body (new version with text field)."""
    text: str = Field(..., description="User text in any supported language")


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Graph Statistics                                              ║
# ╚══════════════════════════════════════════════════════════════════╝

class GraphStatsResponse(BaseModel):
    """GET /graph/stats — response."""
    total_nodes: int
    total_relationships: int
    node_counts: dict[str, int] = Field(
        ...,
        description="Node count per label (Dosha, Herb, Symptom, etc.)",
    )


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Vector Search                                                 ║
# ╚══════════════════════════════════════════════════════════════════╝

class VectorSearchRequest(BaseModel):
    """POST /vector/search — body."""
    query: str = Field(..., description="Natural-language search query")
    top_k: int = Field(default=5, ge=1, le=20)
    min_score: float = Field(default=0.0, ge=0.0, le=1.0)
    category: Optional[str] = Field(
        None,
        description="Filter by category: herb, symptom, dosha, diet, lifestyle",
    )


class VectorSearchResult(BaseModel):
    """A single vector search hit."""
    chunk_id: str
    text: str
    score: float = Field(..., description="Cosine similarity (0–1)")
    source_title: str = ""
    source_type: str = ""
    category: str = ""


class VectorSearchResponse(BaseModel):
    """POST /vector/search — response."""
    query: str
    results: list[VectorSearchResult]
    total_results: int


class VectorStatsResponse(BaseModel):
    """GET /vector/stats — response."""
    total_vectors: int
    dimension: int
    categories: dict[str, int] = Field(default_factory=dict)
    source_types: dict[str, int] = Field(default_factory=dict)


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Corpus Ingestion                                              ║
# ╚══════════════════════════════════════════════════════════════════╝

class IngestionResponse(BaseModel):
    """POST /ingest — response."""
    files_processed: int
    total_chunks: int
    source_breakdown: dict[str, int] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)


class CorpusStatsResponse(BaseModel):
    """GET /corpus/stats — response."""
    total_files: int
    supported_files: int
    file_list: list[str] = Field(default_factory=list)
    vector_store: Optional[dict] = Field(
        None,
        description="Vector store stats (if available)",
    )


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Hybrid Graph + Semantic Retrieval                              ║
# ╚══════════════════════════════════════════════════════════════════╝


class HybridHerbRecommendation(BaseModel):
    """A single herb recommendation returned by the hybrid retriever."""
    herb_name: str
    score: float = Field(..., description="Final merged score after weighting")
    source: str = Field(..., description="graph | semantic | both")
    description: str = ""
    properties: dict[str, str] = Field(
        default_factory=dict,
        description="Additional herb attributes from the graph (e.g. rasa, guna)",
    )
    relationship_path: list[str] = Field(
        default_factory=list,
        description="Human-readable path(s) in the graph that led to this herb",
    )
    contraindications: list[dict[str, str]] = Field(default_factory=list)
    sources: list[dict[str, str]] = Field(default_factory=list)


class HybridMatchedDosha(BaseModel):
    """A dosha identified via graph traversal."""
    dosha: str
    symptom_count: int
    matched_symptoms: list[str] = Field(
        default_factory=list,
        description="Subset of symptoms that mapped to this dosha in the graph",
    )


class HybridSupportingChunk(BaseModel):
    """A supporting semantic chunk from the FAISS vector store."""
    chunk_id: str
    text: str
    score: float = Field(..., description="Cosine similarity (0–1)")
    source_title: str = ""
    source_type: str = ""
    category: str = ""


class HybridResults(BaseModel):
    """
    Merged output from the HybridRetriever.

    Used as the response model for POST /retrieve.
    """
    recommended_herbs: list[HybridHerbRecommendation]
    matched_doshas: list[HybridMatchedDosha]
    supporting_chunks: list[HybridSupportingChunk]
    graph_confidence: float = Field(
        ...,
        description="0–1 score based on how many symptoms could be mapped in the graph",
    )
    semantic_confidence: float = Field(
        ...,
        description="Average cosine similarity of returned semantic chunks",
    )
    retrieval_source: str = Field(
        ...,
        description="graph | semantic | hybrid — which backends contributed",
    )
    query_type: str = Field(
        ...,
        description="Detected query type: 'factual' or 'explanatory'",
    )
    weights_used: dict[str, float] = Field(
        default_factory=dict,
        description="The exact graph/semantic weights used for scoring",
    )


class HybridRetrieveRequest(BaseModel):
    """POST /retrieve — body."""
    symptoms: list[str] = Field(
        default_factory=list,
        description="Symptom list to seed graph traversal",
    )
    query: str = Field(
        ...,
        description="Natural-language question to drive semantic search and weighting",
    )
    top_k: int = Field(
        default=8,
        ge=1,
        le=20,
        description="Maximum number of herb recommendations and semantic chunks",
    )


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Symptom Extraction (Step 7)                                    ║
# ╚══════════════════════════════════════════════════════════════════╝


class SymptomExtractRequest(BaseModel):
    """POST /extract-symptoms — body."""
    text: str
    language: str = Field(default="en", description="ISO-639-1 language code")


class SymptomExtractResponse(BaseModel):
    """POST /extract-symptoms — response."""
    raw_symptoms: list[str] = Field(default_factory=list)
    matched_symptoms: list[str] = Field(default_factory=list)
    unmatched_symptoms: list[str] = Field(default_factory=list)
    severity_hints: list[str] = Field(default_factory=list)
    language_detected: str = "en"
    severity_level: str = Field(..., examples=["mild", "moderate", "severe"])


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Recommendation Pipeline (Steps 8–9)                            ║
# ╚══════════════════════════════════════════════════════════════════╝


class RecommendPipelineRequest(BaseModel):
    """POST /recommend — body (pipeline version)."""
    symptoms: str = Field(..., description="Free-text symptom description")
    prakriti_type: Optional[str] = Field(
        None, description="Optional Prakriti type, e.g. 'Vata' or 'Vata-Pitta'"
    )
    conditions: list[str] = Field(
        default_factory=list,
        description="Known conditions for contraindication filtering (e.g. Pregnancy)",
    )
    age: Optional[int] = Field(
        None,
        ge=0,
        le=130,
        description="Optional user age for age-based herb safety filtering.",
    )
    language: str = Field(default="en", description="ISO-639-1 language code")


class HerbScore(BaseModel):
    name: str
    score: float = 0.0
    source: str = Field(default="graph", description="graph | semantic | both")
    graph_score: float = 0.0
    semantic_score: float = 0.0
    hybrid_boost: float = 0.0
    final_score: float = 0.0


class Citation(BaseModel):
    source_type: str = Field(..., description="classical | modern")
    title: str = ""
    passage: str = ""
    chapter: str = ""
    year: str = ""
    doi: str = ""


class RestrictionItem(BaseModel):
    herb: str = ""
    status: str = Field(default="allowed", description="allowed | blocked | review_required")
    scope: str = Field(default="age", description="age | condition")
    reason: str = ""
    age_group: str = ""


class RecommendationResult(BaseModel):
    symptoms_extracted: list[str] = Field(default_factory=list)
    dosha_imbalance: str = ""
    severity_level: str = Field(..., examples=["mild", "moderate", "severe"])
    recommendations: list[HerbScore] = Field(default_factory=list)
    groq_reasoning: str = ""
    citations: list[Citation] = Field(default_factory=list)
    confidence: str = Field(default="low", description="high | moderate | low")
    safety_note: str = ""
    warnings: list[str] = Field(default_factory=list)
    blocked_herbs: list[str] = Field(default_factory=list)
    age_group: str = ""
    restrictions: list[RestrictionItem] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    restriction_summary: dict[str, int] = Field(default_factory=dict)
    graph_path: list[str] = Field(default_factory=list)
    retrieval_source: str = Field(default="hybrid", description="graph | semantic | hybrid")
    escalate: bool = False


class SafetyCheckRequest(BaseModel):
    """POST /safety-check — body."""
    herbs: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    age: Optional[int] = Field(default=None, ge=0, le=130)
    severity: str = Field(default="mild", examples=["mild", "moderate", "severe"])


class SafetyResult(BaseModel):
    safe: bool
    escalate: bool
    flagged_herbs: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    safe_herbs: list[str] = Field(default_factory=list)
    age_group: str = ""
    restrictions: list[RestrictionItem] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    summary: dict[str, int] = Field(default_factory=dict)
    message: str


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Query Preprocessing (5-Phase Pipeline)                         ║
# ╚══════════════════════════════════════════════════════════════════╝

class PreprocessQueryRequest(BaseModel):
    """POST /preprocess-query — body."""
    text: str = Field(
        ...,
        description="Raw user input (may contain typos, mixed grammar, etc.)",
        examples=["i an feeling kleepless and hav hedache"],
    )


class PreprocessQueryResponse(BaseModel):
    """POST /preprocess-query — 5-phase pipeline response."""
    corrected_text: str = Field(
        ...,
        description="Spelling/grammar corrected version of the original input",
    )
    intent: str = Field(
        ...,
        description="'medical' if health-related, 'non_medical' otherwise",
        examples=["medical"],
    )
    symptoms: list[str] = Field(
        default_factory=list,
        description="Normalised medical symptom terms (empty for non_medical)",
        examples=[["insomnia", "headache"]],
    )
    is_safe: bool = Field(
        ...,
        description="False if self-harm, emergency, or severe distress detected",
    )
    reason: str = Field(
        ...,
        description="One-sentence validation note",
    )
