"""
Ayurvedic Intelligence System — Recommender Orchestrator
────────────────────────────────────────────────────────
Runs the full end-to-end pipeline:
extract → severity gate → hybrid retrieve → safety filter → Groq reasoning → citations
"""

from __future__ import annotations

import json
import logging
import traceback
from typing import Any

from groq import Groq

from config import settings
from engine.symptom_extractor import get_extractor
from engine.hybrid_retriever import get_retriever
from engine.safety_checker import get_checker
from engine.citation_builder import get_builder

logger = logging.getLogger(__name__)


class Recommender:
    def __init__(self) -> None:
        # ── Validate API key at init ─────────────────────────────
        api_key = settings.groq_api_key
        if not api_key or api_key == "gsk_PLACEHOLDER":
            logger.error(
                "GROQ_API_KEY is missing or still set to placeholder! "
                "LLM calls will fail. Set a real key in .env"
            )
        else:
            logger.info(
                "Groq client initialised — model=%s, key=%s…%s",
                settings.groq_model,
                api_key[:8],
                api_key[-4:],
            )
        self._client = Groq(api_key=api_key)

    def _groq_reason(
        self,
        symptom_text: str,
        extracted: dict[str, Any],
        prakriti_type: str | None,
        top_herbs: list[dict[str, Any]],
        graph_paths: list[str],
        supporting_chunks: list[dict[str, Any]],
    ) -> str:
        """
        Produce a 150–200 word grounded explanation using ONLY retrieved context.
        """
        herbs_list = [
            f"- {h.get('herb_name')} (score={h.get('score')}, source={h.get('source')})"
            for h in top_herbs
        ]
        chunks_list = []
        for c in supporting_chunks[:6]:
            chunks_list.append(
                f"- ({c.get('source_title','')}, {c.get('source_type','')}) {c.get('text','')}"
            )

        user_prompt = (
            "You are an Ayurvedic assistant. Use ONLY the provided context. "
            "Do NOT introduce any herbs not listed in the retrieved herbs. "
            "Explain graph reasoning paths clearly and mention source type "
            "(classical vs modern). Keep the answer between 150 and 200 words.\n\n"
            f"User symptom text: {symptom_text}\n"
            f"Extracted matched symptoms: {extracted.get('matched_symptoms', [])}\n"
            f"Prakriti type (if provided): {prakriti_type or 'unknown'}\n\n"
            "Top herbs (retrieved):\n"
            + "\n".join(herbs_list or ["- (none)"])
            + "\n\nGraph relationship path(s):\n"
            + "\n".join(f"- {p}" for p in (graph_paths[:10] or ["(none)"]))
            + "\n\nSupporting semantic chunks:\n"
            + "\n".join(chunks_list or ["- (none)"])
            + "\n\nReturn a concise grounded explanation."
        )

        try:
            completion = self._client.chat.completions.create(
                model=settings.groq_model,
                temperature=0.3,
                max_tokens=260,
                messages=[
                    {"role": "system", "content": "You are a grounded medical-style explainer."},
                    {"role": "user", "content": user_prompt},
                ],
            )
            return (completion.choices[0].message.content or "").strip()
        except Exception as exc:
            logger.error(
                "Groq reasoning FAILED — type=%s model=%s error=%s",
                type(exc).__name__,
                settings.groq_model,
                exc,
            )
            logger.error("Full traceback:\n%s", traceback.format_exc())
            # Deterministic fallback explanation
            herbs = ", ".join([h.get("herb_name", "") for h in top_herbs if h.get("herb_name")])
            herbs = herbs or "no herbs"
            return (
                f"Based on extracted symptoms {extracted.get('matched_symptoms', [])}, "
                f"the retriever suggested {herbs}. This response is generated without LLM "
                f"because the LLM call failed; please review sources and contraindications."
            )

    def recommend(
        self,
        symptom_text: str,
        prakriti_type: str | None = None,
        conditions: list[str] | None = None,
        age: int | None = None,
        language: str = "en",
    ) -> dict[str, Any]:
        """
        Run full pipeline and return RecommendationResult-compatible dict.
        """
        conditions = conditions or []

        extractor = get_extractor()
        extraction = extractor.extract_symptoms(symptom_text, language=language)

        severity_level = extraction.get("severity_level", "mild")
        matched_symptoms = extraction.get("matched_symptoms") or extraction.get("raw_symptoms", [])

        # Immediate escalation
        if severity_level == "severe":
            return {
                "symptoms_extracted": matched_symptoms,
                "dosha_imbalance": "",
                "severity_level": severity_level,
                "recommendations": [],
                "groq_reasoning": "",
                "citations": [],
                "confidence": "low",
                "safety_note": "Please consult a doctor immediately.",
                "warnings": [],
                "blocked_herbs": [],
                "age_group": "",
                "restrictions": [],
                "contradictions": [],
                "restriction_summary": {},
                "graph_path": [],
                "retrieval_source": "graph",
                "escalate": True,
            }

        retriever = get_retriever()
        hybrid = retriever.hybrid_search(matched_symptoms, symptom_text)

        # Convert HybridResults (dataclasses) into dicts we can pass around
        herbs = [
            {
                "herb_name": h.herb_name,
                "score": h.score,
                "source": h.source,
                "graph_score": getattr(h, "graph_score", 0.0),
                "semantic_score": getattr(h, "semantic_score", 0.0),
                "hybrid_boost": getattr(h, "hybrid_boost", 0.0),
                "final_score": getattr(h, "final_score", 0.0),
                "contraindications": h.contraindications,
                "sources": h.sources,
                "relationship_path": h.relationship_path,
                **(getattr(h, "properties", {}) or {}),
            }
            for h in (hybrid.recommended_herbs or [])
        ]

        chunks = [
            {
                "chunk_id": c.chunk_id,
                "text": c.text,
                "score": c.score,
                "source_title": c.source_title,
                "source_type": c.source_type,
                "category": c.category,
            }
            for c in (hybrid.supporting_chunks or [])
        ]

        # Safety filtering by conditions
        checker = get_checker()
        safety = checker.check(
            herbs=herbs,
            user_conditions=conditions,
            severity_level=severity_level,
            age=age,
            symptom_text=symptom_text,
        )
        safe_herbs = safety.get("safe_herbs", [])
        restrictions = safety.get("restrictions", [])
        contradictions = safety.get("contradictions", [])
        warnings = safety.get("warnings", [])
        age_group = str(safety.get("age_group", "") or "")
        restriction_summary = safety.get("summary", {}) or {}

        top_herbs = (safe_herbs or [])[:3]
        graph_paths: list[str] = []
        for h in top_herbs:
            rp = h.get("relationship_path") or []
            if isinstance(rp, list):
                graph_paths.extend([str(x) for x in rp if str(x).strip()])

        # Dosha imbalance from graph
        dosha_imbalance = ""
        if hybrid.matched_doshas:
            dosha_imbalance = hybrid.matched_doshas[0].dosha

        # Groq final reasoning
        if contradictions:
            groq_reasoning = (
                "Recommendations were withheld because the submitted age information conflicts "
                "with the reported symptoms or conditions. Fix the contradiction before retrying."
            )
        elif not top_herbs and restrictions:
            groq_reasoning = (
                "Automatic herbal recommendations were withheld because all candidate herbs were "
                "blocked or require clinician review under the current age or condition restrictions."
            )
        else:
            groq_reasoning = self._groq_reason(
                symptom_text=symptom_text,
                extracted=extraction,
                prakriti_type=prakriti_type,
                top_herbs=top_herbs,
                graph_paths=graph_paths,
                supporting_chunks=chunks,
            )

        # Citations + confidence
        builder = get_builder()
        citation_pack = builder.build_citations(herbs=top_herbs, chunks=chunks)
        citations = citation_pack.get("citations", [])
        confidence = citation_pack.get("confidence", "low")
        uncertainty = citation_pack.get("uncertainty", "")

        safety_note = safety.get("message", "")
        if uncertainty:
            safety_note = (safety_note + " " + uncertainty).strip()

        return {
            "symptoms_extracted": matched_symptoms,
            "dosha_imbalance": dosha_imbalance,
            "severity_level": severity_level,
            "recommendations": [
                {
                    "name": h.get("herb_name"),
                    "score": h.get("score"),
                    "source": h.get("source"),

                    "graph_score": h.get("graph_score", 0.0),
                    "semantic_score": h.get("semantic_score", 0.0),
                    "hybrid_boost": h.get("hybrid_boost", 0.0),
                    "final_score": h.get("final_score", 0.0),
                }
                for h in safe_herbs[:5]
            ],
            "groq_reasoning": groq_reasoning,
            "citations": citations,
            "confidence": confidence,
            "safety_note": safety_note,
            "warnings": warnings,
            "blocked_herbs": safety.get("flagged_herbs", []),
            "age_group": age_group,
            "restrictions": restrictions,
            "contradictions": contradictions,
            "restriction_summary": restriction_summary,
            "graph_path": graph_paths[:15],
            "retrieval_source": hybrid.retrieval_source,
            "escalate": bool(safety.get("escalate", False)),
        }


_recommender: Recommender | None = None


def get_recommender() -> Recommender:
    global _recommender
    if _recommender is None:
        _recommender = Recommender()
    return _recommender

