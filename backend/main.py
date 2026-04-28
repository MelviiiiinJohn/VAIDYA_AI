"""
Ayurvedic Intelligence System — FastAPI Application
────────────────────────────────────────────────────
Entry point for the backend.  `uvicorn main:app --reload`

On startup the app seeds the NetworkX knowledge graph (if empty)
and warms up the FAISS vector store.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from models import (
    # Prakriti
    PrakritiRequest,
    PrakritiResponse,
    DoshaScore,
    Dosha,
    # Recommend
    RecommendRequest,
    RecommendResponse,
    Recommendation,
    GraphRelationship,
    SourceCitation,
    SourceType,
    ConfidenceLevel,
    # Herb
    HerbDetail,
    # Diet & Lifestyle
    DietLifestyleRequest,
    DietLifestyleResponse,
    DietItem,
    LifestyleItem,
    # Translation
    TranslateRequest,
    TranslateResponse,
    TranslationRequest,
    # Graph
    GraphStatsResponse,
    # Vector
    VectorSearchRequest,
    VectorSearchResponse,
    VectorSearchResult,
    VectorStatsResponse,
    # Corpus ingestion
    IngestionResponse,
    CorpusStatsResponse,
    # Hybrid retrieval
    HybridRetrieveRequest,
    HybridResults,
    HybridHerbRecommendation,
    HybridMatchedDosha,
    HybridSupportingChunk,
    # Symptoms + pipeline recommend + safety
    SymptomExtractRequest,
    SymptomExtractResponse,
    RecommendPipelineRequest,
    RecommendationResult,
    SafetyCheckRequest,
    SafetyResult,
    # Query preprocessing
    PreprocessQueryRequest,
    PreprocessQueryResponse,
)
from engine.graph_store import (
    seed_initial_data,
    get_graph_stats,
    close_driver,
)
from engine.vector_store import get_vector_store
from engine.pipeline import ingest_corpus
from engine.hybrid_retriever import get_retriever
from engine.prakriti_engine import get_engine
from engine.symptom_extractor import get_extractor
from engine.recommender import get_recommender
from engine.safety_checker import get_checker
from engine.query_preprocessor import get_preprocessor

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────
# Lifecycle (startup / shutdown)
# ──────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(application: FastAPI):
    """Seed the knowledge graph on startup; save on shutdown."""
    # ── Graph seeding (NetworkX) ──
    logger.info("Starting up — checking knowledge graph …")
    result = seed_initial_data()
    logger.info("Seed result: %s", result)

    # ── Warm up vector store (loads from disk if available) ──
    try:
        store = get_vector_store()
        logger.info("Vector store ready: %d vectors", store.size)
        if store.size == 0:
            logger.warning("Vector store is empty. Attempting automatic corpus ingestion.")
            ingest_summary = ingest_corpus(reset_index=True)
            logger.info("Automatic ingestion result: %s", ingest_summary)
            logger.info("Vector store ready after ingestion: %d vectors", store.size)
    except Exception as exc:
        logger.warning("Could not init vector store: %s", exc)

    yield
    close_driver()
    logger.info("Shutdown complete. Goodbye.")


# ──────────────────────────────────────────────────────────────
# App setup
# ──────────────────────────────────────────────────────────────

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    description=(
        "A personalized Ayurvedic recommendation engine that analyses "
        "symptoms, detects dosha imbalance, and suggests herbs / diet / "
        "lifestyle changes — backed by a Neo4j knowledge graph and "
        "FAISS vector retrieval with full source citations."
    ),
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# ──────────────────────────────────────────────────────────────
# Health check
# ──────────────────────────────────────────────────────────────

@app.get("/", tags=["health"])
async def root():
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "status": "operational",
    }


# ╔══════════════════════════════════════════════════════════════╗
# ║  GET /graph/stats                                           ║
# ╚══════════════════════════════════════════════════════════════╝

@app.get(
    "/graph/stats",
    response_model=GraphStatsResponse,
    tags=["graph"],
    summary="Knowledge graph statistics",
)
async def graph_stats():
    """
    Returns total nodes, total relationships, and count per
    node label (Dosha, Herb, Symptom, Condition, Season, Source).
    """
    try:
        return get_graph_stats()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Neo4j unavailable: {exc}",
        )

# ╔══════════════════════════════════════════════════════════════╗
# ║  POST /vector/search                                        ║
# ╚══════════════════════════════════════════════════════════════╝

@app.post(
    "/vector/search",
    response_model=VectorSearchResponse,
    tags=["vector"],
    summary="Semantic search over Ayurvedic text chunks",
)
async def vector_search(body: VectorSearchRequest):
    """
    Embeds the query and searches the FAISS index for the most
    semantically similar Ayurvedic text chunks.
    """
    store = get_vector_store()

    if store.size == 0:
        return VectorSearchResponse(
            query=body.query, results=[], total_results=0
        )

    results = store.search(
        query=body.query,
        top_k=body.top_k,
        min_score=body.min_score,
        category_filter=body.category,
    )

    return VectorSearchResponse(
        query=body.query,
        results=[
            VectorSearchResult(
                chunk_id=r.chunk_id,
                text=r.text,
                score=r.score,
                source_title=r.metadata.source_title,
                source_type=r.metadata.source_type,
                category=r.metadata.category,
            )
            for r in results
        ],
        total_results=len(results),
    )


# ╔══════════════════════════════════════════════════════════════╗
# ║  GET /vector/stats                                          ║
# ╚══════════════════════════════════════════════════════════════╝

@app.get(
    "/vector/stats",
    response_model=VectorStatsResponse,
    tags=["vector"],
    summary="Vector store statistics",
)
async def vector_stats():
    """Returns total vectors, dimension, and counts by category."""
    store = get_vector_store()
    return store.get_stats()


# ╔══════════════════════════════════════════════════════════════╗
# ║  POST /ingest                                               ║
# ╚══════════════════════════════════════════════════════════════╝

@app.post(
    "/ingest",
    response_model=IngestionResponse,
    tags=["corpus"],
    summary="Ingest corpus files into the vector store",
)
async def trigger_ingestion():
    """
    Reads all PDF/TXT files from data/corpus/, extracts text,
    chunks, embeds, and stores in FAISS. Returns a summary.
    """
    try:
        result = ingest_corpus()
        return IngestionResponse(**result)
    except Exception as exc:
        logger.error("Ingestion failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


# ╔══════════════════════════════════════════════════════════════╗
# ║  GET /corpus/stats                                          ║
# ╚══════════════════════════════════════════════════════════════╝

@app.get(
    "/corpus/stats",
    response_model=CorpusStatsResponse,
    tags=["corpus"],
    summary="Corpus and vector store statistics",
)
async def corpus_stats():
    """Returns info about files in data/corpus/ and the vector store."""
    from pathlib import Path
    from engine.ingester import SUPPORTED_EXTENSIONS

    corpus_dir = Path(settings.data_dir) / "corpus"
    all_files = list(corpus_dir.iterdir()) if corpus_dir.exists() else []
    supported = [
        f.name for f in all_files
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    ]

    store = get_vector_store()

    return CorpusStatsResponse(
        total_files=len(all_files),
        supported_files=len(supported),
        file_list=sorted(supported),
        vector_store=store.get_stats(),
    )


# ╔══════════════════════════════════════════════════════════════╗
# ║  POST /extract-symptoms                                     ║
# ╚══════════════════════════════════════════════════════════════╝


@app.post(
    "/extract-symptoms",
    response_model=SymptomExtractResponse,
    tags=["symptoms"],
    summary="Extract and match symptoms from free text",
)
async def extract_symptoms(body: SymptomExtractRequest):
    extractor = get_extractor()
    result = extractor.extract_symptoms(body.text, language=body.language)
    return SymptomExtractResponse(**result)


# ╔══════════════════════════════════════════════════════════════╗
# ║  POST /safety-check                                         ║
# ╚══════════════════════════════════════════════════════════════╝


@app.post(
    "/safety-check",
    response_model=SafetyResult,
    tags=["safety"],
    summary="Safety check herbs against conditions and severity",
)
async def safety_check(body: SafetyCheckRequest):
    checker = get_checker()
    # Minimal structure for the safety checker: [{'herb_name': ...}] so it can match contraindications if present.
    herbs = [{"herb_name": h} for h in body.herbs]
    res = checker.check(
        herbs=herbs,
        user_conditions=body.conditions,
        severity_level=body.severity,
        age=body.age,
    )
    return SafetyResult(
        safe=bool(res.get("safe", False)),
        escalate=bool(res.get("escalate", False)),
        flagged_herbs=res.get("flagged_herbs", []),
        warnings=res.get("warnings", []),
        safe_herbs=[h.get("herb_name", "") for h in res.get("safe_herbs", []) if h.get("herb_name")],
        age_group=str(res.get("age_group", "") or ""),
        restrictions=res.get("restrictions", []),
        contradictions=res.get("contradictions", []),
        summary=res.get("summary", {}),
        message=str(res.get("message", "")),
    )


# ╔══════════════════════════════════════════════════════════════╗
# ║  POST /retrieve                                             ║
# ╚══════════════════════════════════════════════════════════════╝


@app.post(
    "/retrieve",
    response_model=HybridResults,
    tags=["retrieval"],
    summary="Hybrid graph + semantic retrieval for Ayurvedic recommendations",
)
async def hybrid_retrieve(body: HybridRetrieveRequest):
    """
    Runs a hybrid retrieval pipeline:

    - Traverses the NetworkX knowledge graph from symptoms to doshas and herbs.
    - Performs semantic search over the FAISS vector store using the natural-language query.
    - Merges both signals into a single ranked list of herb recommendations.
    """
    retriever = get_retriever()
    raw = retriever.hybrid_search(
        symptoms=body.symptoms,
        query=body.query,
        top_k=body.top_k,
    )

    # Map internal dataclass results to the public Pydantic schema
    # so FastAPI can serialise them to JSON correctly.
    recommended_herbs = [
        HybridHerbRecommendation(
            herb_name=h.herb_name,
            score=h.score,
            source=h.source,
            description=h.description,
            properties=h.properties,
            relationship_path=h.relationship_path,
            contraindications=h.contraindications,
            sources=h.sources,
        )
        for h in raw.recommended_herbs
    ]

    matched_doshas = [
        HybridMatchedDosha(
            dosha=d.dosha,
            symptom_count=d.symptom_count,
            matched_symptoms=d.matched_symptoms,
        )
        for d in raw.matched_doshas
    ]

    supporting_chunks = [
        HybridSupportingChunk(
            chunk_id=c.chunk_id,
            text=c.text,
            score=c.score,
            source_title=c.source_title,
            source_type=c.source_type,
            category=c.category,
        )
        for c in raw.supporting_chunks
    ]

    return HybridResults(
        recommended_herbs=recommended_herbs,
        matched_doshas=matched_doshas,
        supporting_chunks=supporting_chunks,
        graph_confidence=raw.graph_confidence,
        semantic_confidence=raw.semantic_confidence,
        retrieval_source=raw.retrieval_source,
        query_type=raw.query_type,
        weights_used=dict(raw.weights_used),
    )

# ╔══════════════════════════════════════════════════════════════╗
# ║  POST /assess-prakriti                                      ║
# ╚══════════════════════════════════════════════════════════════╝
@app.post(
    "/assess-prakriti",
    tags=["prakriti"],
    summary="Analyse questionnaire answers to determine Prakriti (body constitution)",
)
async def assess_prakriti(body: PrakritiRequest):
    engine = get_engine()
    return engine.calculate_prakriti(body.answers)

@app.get("/prakriti/questions", tags=["prakriti"])
async def get_prakriti_questions():
    engine = get_engine()
    return engine.get_questions()

@app.get("/prakriti/recommendations/{prakriti_type}", tags=["prakriti"])
async def get_prakriti_recommendations(prakriti_type: str):
    engine = get_engine()
    return engine.get_prakriti_recommendations(prakriti_type)



# ╔══════════════════════════════════════════════════════════════╗
# ║  POST /recommend                                            ║
# ╚══════════════════════════════════════════════════════════════╝

@app.post(
    "/recommend",
    tags=["recommendations"],
    response_model=RecommendationResult,
    summary="End-to-end recommendations pipeline (extract → retrieve → safety → Groq → citations)",
)
async def recommend(body: RecommendPipelineRequest):
    from engine.translator import translator
    recommender = get_recommender()

    # ── Step 0: Preprocess (typo correction + intent + safety gate) ──
    preprocessor = get_preprocessor()
    pre = preprocessor.preprocess(body.symptoms)
    logger.info(
        "Preprocessor result | intent=%s safe=%s symptoms=%s corrected='%s'",
        pre['intent'], pre['is_safe'], pre['symptoms'], pre['corrected_text'],
    )

    # Reject non-medical queries immediately
    if pre["intent"] == "non_medical":
        return RecommendationResult(
            symptoms_extracted=[],
            dosha_imbalance="",
            severity_level="mild",
            recommendations=[],
            groq_reasoning=(
                "Your query does not appear to be a health or medical question. "
                "Please describe your symptoms or health concerns so I can help."
            ),
            citations=[],
            confidence="low",
            safety_note="non_medical",
            graph_path=[],
            retrieval_source="none",
            escalate=False,
        )

    # Reject unsafe queries immediately
    if not pre["is_safe"]:
        return RecommendationResult(
            symptoms_extracted=[],
            dosha_imbalance="",
            severity_level="severe",
            recommendations=[],
            groq_reasoning=(
                "Your message indicates a possible emergency or crisis situation. "
                "Please contact emergency services or a mental health professional immediately. "
                "If you are in India, call iCall: 9152987821."
            ),
            citations=[],
            confidence="low",
            safety_note="emergency_or_self_harm",
            graph_path=[],
            retrieval_source="none",
            escalate=True,
        )

    # Use the typo-corrected text for all downstream steps
    corrected_symptoms = pre["corrected_text"]

    # ── Step 1: Detect language (on corrected text) ──
    lang = translator.detect_language(corrected_symptoms)

    # ── Step 2: Translate if not English ──
    processed_text = corrected_symptoms
    if lang != "en":
        processed_text = translator.translate_to_english(corrected_symptoms, lang)
        logger.info("Translated query from %s to English: %s", lang, processed_text)

    # ── Step 3: Full recommendation pipeline on clean text ──
    result = recommender.recommend(
        symptom_text=processed_text,
        prakriti_type=body.prakriti_type,
        conditions=body.conditions,
        age=body.age,
        language="en",
    )
    return RecommendationResult(**result)


# ╔══════════════════════════════════════════════════════════════╗
# ║  GET /herb/{name}                                           ║
# ╚══════════════════════════════════════════════════════════════╝

@app.get("/herb/{name}")
async def get_herb(name: str):
    from engine.graph_store import get_graph
    g = get_graph()
    name_lower = name.lower()
    matched_node = None
    
    # Search all nodes with label "Herb" for case-insensitive name match
    for node, data in g.nodes(data=True):
        if data.get("label") == "Herb":
            node_name = data.get("name", "").lower()
            bare_id = node.split(":", 1)[-1].lower() if ":" in node else node.lower()
            if name_lower == node_name or name_lower == bare_id:
                matched_node = node
                break
                
    if not matched_node:
        raise HTTPException(status_code=404, detail=f"Herb '{name}' not found")
    
    node_data = g.nodes[matched_node]
    related_doshas = []
    contraindications = []
    sources = []
    
    # 1. Sources: Herb -(CITED_IN/SOURCED_FROM)-> Source
    # 2. Contraindications: Herb -(CONTRAINDICATED_IN/FOR)-> Condition
    for _, neighbor, edge_data in g.edges(matched_node, data=True):
        n_data = g.nodes[neighbor]
        n_label = n_data.get("label", "")
        rel = edge_data.get("relationship", "")
        
        if n_label == "Source":
            sources.append(n_data.get("name", neighbor))
        elif n_label == "Condition":
            if rel in ("CONTRAINDICATED_IN", "CONTRAINDICATED_FOR"):
                contraindications.append(n_data.get("name", neighbor))
                
    # 3. Related Doshas: Dosha -(PACIFIED_BY)-> Herb
    for node, data in g.nodes(data=True):
        if data.get("label") == "Dosha":
            if g.has_edge(node, matched_node):
                edge_data = g.get_edge_data(node, matched_node)
                if edge_data.get("relationship") == "PACIFIED_BY":
                    related_doshas.append(data.get("name", node))
    
    return {
        "name": node_data.get("name", matched_node),
        "related_doshas": sorted(list(set(related_doshas))),
        "contraindications": sorted(list(set(contraindications))),
        "sources": sorted(list(set(sources))),
        "type": "Herb"
    }

@app.get("/herbs")
async def get_all_herbs():
    from engine.graph_store import get_graph
    g = get_graph()
    herb_names = []
    for _, data in g.nodes(data=True):
        if data.get("label") == "Herb":
            name = data.get("name")
            if name:
                herb_names.append(name)
    
    unique_herbs = sorted(list(set(herb_names)))
    return {
        "herbs": unique_herbs,
        "total": len(unique_herbs)
    }


# ╔══════════════════════════════════════════════════════════════╗
# ║  POST /diet-lifestyle                                       ║
# ╚══════════════════════════════════════════════════════════════╝

@app.post(
    "/diet-lifestyle",
    response_model=DietLifestyleResponse,
    tags=["diet-lifestyle"],
    summary="Get dosha-specific diet and lifestyle recommendations",
)
async def diet_lifestyle(body: DietLifestyleRequest):
    """
    Returns personalised diet and lifestyle advice based on the
    detected dosha imbalance, current symptoms, and season.

    **Stub** — returns fixed Vata-pacifying diet & routines.
    """
    return DietLifestyleResponse(
        dosha_imbalance=body.dosha_imbalance,
        diet_recommendations=[
            DietItem(
                food="Warm cooked grains (rice, oats)",
                action="favor",
                reason="Warm, moist foods pacify Vata's cold and dry qualities.",
                citation=SourceCitation(
                    source_type=SourceType.CLASSICAL,
                    text_name="Ashtanga Hridayam",
                    chapter_or_id="Sutra Sthana, Ch. 6",
                    relevant_passage=(
                        "Vata is pacified by foods that are warm, "
                        "unctuous, and nourishing in nature."
                    ),
                ),
            ),
            DietItem(
                food="Raw salads and cold beverages",
                action="avoid",
                reason="Cold, rough foods aggravate Vata dosha.",
            ),
        ],
        lifestyle_recommendations=[
            LifestyleItem(
                practice="Abhyanga (warm oil self-massage)",
                timing="morning",
                reason=(
                    "Sesame oil massage calms the nervous system and "
                    "counteracts Vata's dryness."
                ),
                citation=SourceCitation(
                    source_type=SourceType.CLASSICAL,
                    text_name="Charaka Samhita",
                    chapter_or_id="Sutra Sthana, Ch. 5",
                    relevant_passage=(
                        "Abhyanga is prescribed daily for Vata types to "
                        "promote strength, nourishment, and longevity."
                    ),
                ),
            ),
            LifestyleItem(
                practice="Maintain a consistent daily routine (Dinacharya)",
                timing="all day",
                reason=(
                    "Regularity stabilises Vata, which is inherently "
                    "variable and mobile."
                ),
            ),
        ],
        seasonal_notes=(
            f"During {body.season or 'the current season'}, favour warm, "
            "grounding foods and avoid excessive travel or stimulation."
        ),
    )


# ╔══════════════════════════════════════════════════════════════╗
# ║  POST /translate-query                                      ║
# ╚══════════════════════════════════════════════════════════════╝

@app.post("/translate-query")
async def translate_query(request: TranslationRequest):
    from engine.translator import translator
    detected = translator.detect_language(request.text)
    translated = translator.translate_to_english(request.text, detected)
    return {
        "original": request.text,
        "translated": translated,
        "detected_language": detected,
        "language_name": {
            "en":"English","hi":"Hindi","mr":"Marathi",
            "ta":"Tamil","te":"Telugu","bn":"Bengali",
            "kn":"Kannada","ml":"Malayalam"
        }.get(detected, detected)
    }


# ╔══════════════════════════════════════════════════════════════════╗
# ║  POST /preprocess-query                                         ║
# ╚══════════════════════════════════════════════════════════════════╝

@app.post(
    "/preprocess-query",
    response_model=PreprocessQueryResponse,
    tags=["preprocessing"],
    summary="5-phase medical query preprocessing (normalise → intent → symptoms → safety → validate)",
)
async def preprocess_query(body: PreprocessQueryRequest):
    """
    Runs a 5-phase LLM pipeline on the raw user query:
    1. Text Normalization — corrects spelling/grammar
    2. Intent Classification — medical vs non_medical
    3. Symptom Extraction — normalized medical terms
    4. Safety Assessment — flags emergencies/self-harm
    5. Final Validation — consistency + reason
    """
    preprocessor = get_preprocessor()
    result = preprocessor.preprocess(body.text)
    return PreprocessQueryResponse(**result)
