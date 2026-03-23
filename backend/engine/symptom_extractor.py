"""
Ayurvedic Intelligence System — Symptom Extractor
──────────────────────────────────────────────────
Uses Groq LLM to extract symptoms from free text as JSON, then
fuzzy-matches the extracted symptoms to the knowledge graph.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from difflib import get_close_matches
from typing import Any

from groq import Groq

from config import settings
from engine.graph_store import get_all_symptoms

logger = logging.getLogger(__name__)


def _normalise_symptom(s: str) -> str:
    s = re.sub(r"[\(\)\[\]\{\}]", " ", s)
    s = re.sub(r"[^a-zA-Z0-9\s\-]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _fallback_extract(text: str, language: str) -> dict[str, Any]:
    # Deterministic fallback extraction (no LLM).
    raw = re.split(r"[,\n;]+", text)
    raw_symptoms = [
        _normalise_symptom(x) for x in raw
        if _normalise_symptom(x) and len(_normalise_symptom(x)) >= 3
    ]
    return {
        "raw_symptoms": raw_symptoms[:10],
        "severity_hints": [],
        "language_detected": language or "en",
    }


class SymptomExtractor:
    """
    Extract symptoms from user text and map them onto graph symptoms.
    """

    def __init__(self) -> None:
        self._client = Groq(api_key=settings.groq_api_key)

    @staticmethod
    def assess_severity(symptoms: list[str], severity_hints: list[str]) -> str:
        """
        Rules:
        - severe: chest, breathing, acute, unbearable (in symptoms or hints)
        - moderate: 3+ symptoms OR persistent/frequent in hints
        - mild: default
        """
        joined = " ".join([*symptoms, *severity_hints]).lower()
        severe_terms = [
            "chest pain",
            "chest",
            "breathing",
            "shortness of breath",
            "difficulty breathing",
            "acute",
            "unbearable",
            "fainting",
        ]
        if any(t in joined for t in severe_terms):
            return "severe"

        moderate_terms = ["persistent", "frequent", "for weeks", "for days", "recurring"]
        if len(symptoms) >= 3 or any(t in joined for t in moderate_terms):
            return "moderate"

        return "mild"

    def extract_symptoms(self, text: str, language: str = "en") -> dict[str, Any]:
        """
        Calls Groq to extract symptoms as JSON:
          {"raw_symptoms": [], "severity_hints": [], "language_detected": "en"}

        Then fuzzy matches raw symptoms to graph symptoms (difflib).

        Returns:
          raw_symptoms, matched_symptoms, unmatched_symptoms,
          severity_hints, language_detected, severity_level
        """
        prompt = (
            "Extract user symptoms from the text. "
            "Return ONLY valid JSON with keys: raw_symptoms (list of strings), "
            "severity_hints (list of strings), language_detected (2-letter code). "
            "Do not include any extra keys.\n\n"
            f"Text: {text}"
        )

        extracted: dict[str, Any]
        try:
            completion = self._client.chat.completions.create(
                model=settings.groq_model,
                temperature=0.2,
                max_tokens=300,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an information extraction engine. "
                            "Output strict JSON only."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
            )
            content = completion.choices[0].message.content or ""
            extracted = json.loads(content)
        except Exception as exc:
            logger.warning("Groq extraction failed; using fallback: %s", exc)
            extracted = _fallback_extract(text, language)

        raw_symptoms = extracted.get("raw_symptoms") or []
        severity_hints = extracted.get("severity_hints") or []
        language_detected = extracted.get("language_detected") or language or "en"

        if not isinstance(raw_symptoms, list):
            raw_symptoms = []
        if not isinstance(severity_hints, list):
            severity_hints = []

        raw_symptoms = [
            _normalise_symptom(str(s))
            for s in raw_symptoms
            if str(s).strip()
        ]
        severity_hints = [str(x).strip() for x in severity_hints if str(x).strip()]

        graph_symptoms = get_all_symptoms()
        # Log available symptom nodes for debugging / verification
        logger.info("Graph symptoms available for matching: %s", graph_symptoms)
        graph_symptoms_lower = {s.lower(): s for s in graph_symptoms}

        matched: list[str] = []
        unmatched: list[str] = []

        for s in raw_symptoms:
            if not s:
                continue
            # exact match (case-insensitive)
            exact = graph_symptoms_lower.get(s.lower())
            if exact:
                matched.append(exact)
                continue
            # fuzzy match
            candidates = get_close_matches(s, graph_symptoms, n=1, cutoff=0.72)
            if candidates:
                matched.append(candidates[0])
            else:
                unmatched.append(s)

        matched = sorted(set(matched))
        unmatched = sorted(set(unmatched))

        # ── Heuristic mappings for common anxiety / sleep phrases ──
        symptom_text = text
        text_lower = symptom_text.lower()
        graph_set = set(get_all_symptoms())
        if ("anxious" in text_lower or "anxiety" in text_lower):
            if "Anxiety" in graph_set and "Anxiety" not in matched:
                matched.append("Anxiety")
        if ("cannot sleep" in text_lower or "insomnia" in text_lower
                or "can't sleep" in text_lower or "sleep" in text_lower):
            if "Insomnia" in graph_set and "Insomnia" not in matched:
                matched.append("Insomnia")
        if "kidney" in text_lower or "stone" in text_lower:
            if "Kidney Stones" in graph_set and "Kidney Stones" not in matched:
                matched.append("Kidney Stones")
        if "urinary" in text_lower or "urine" in text_lower:
            if "Urinary Issues" in graph_set and "Urinary Issues" not in matched:
                matched.append("Urinary Issues")
        if "urinary pain" in text_lower or "burning urin" in text_lower:
            if "Urinary Pain" in graph_set and "Urinary Pain" not in matched:
                matched.append("Urinary Pain")
        if "acne" in text_lower or "skin rash" in text_lower or "pimple" in text_lower or "rash" in text_lower:
            if "Acne" in graph_set and "Acne" not in matched:
                matched.append("Acne")
        if ("weight" in text_lower and "gain" in text_lower) or "obese" in text_lower:
            if "Weight Gain" in graph_set and "Weight Gain" not in matched:
                matched.append("Weight Gain")
        if "digest" in text_lower or "bloat" in text_lower or "gas" in text_lower:
            if "Bloating" in graph_set and "Bloating" not in matched:
                matched.append("Bloating")
        if "joint" in text_lower or "arthritis" in text_lower:
            if "Joint Pain" in graph_set and "Joint Pain" not in matched:
                matched.append("Joint Pain")
        if "memory" in text_lower or "brain fog" in text_lower or "focus" in text_lower:
            if "Poor Memory" in graph_set and "Poor Memory" not in matched:
                matched.append("Poor Memory")
        if "hair loss" in text_lower:
            if "Hair Loss" in graph_set and "Hair Loss" not in matched:
                matched.append("Hair Loss")
        if "fever" in text_lower:
            if "Fever" in graph_set and "Fever" not in matched:
                matched.append("Fever")
        if "cough" in text_lower or "cold" in text_lower or "congestion" in text_lower:
            if "Cough" in graph_set and "Cough" not in matched:
                matched.append("Cough")

        if "stress" in text_lower or "stressed" in text_lower or "tension" in text_lower:
            if "Anxiety" in graph_set and "Anxiety" not in matched:
                matched.append("Anxiety")

        if "tired" in text_lower or "fatigue" in text_lower or "exhausted" in text_lower or "sluggish" in text_lower or "weak" in text_lower:
            if "Fatigue" in graph_set and "Fatigue" not in matched:
                matched.append("Fatigue")

        if "depress" in text_lower or "sad" in text_lower or "low mood" in text_lower:
            if "Depression" in graph_set and "Depression" not in matched:
                matched.append("Depression")

        if "focus" in text_lower or "concentrate" in text_lower or "brain fog" in text_lower or "foggy" in text_lower:
            if "Brain Fog" in graph_set and "Brain Fog" not in matched:
                matched.append("Brain Fog")

        if "stomach" in text_lower or "abdomen" in text_lower or "tummy" in text_lower:
            if "Bloating" in graph_set and "Bloating" not in matched:
                matched.append("Bloating")

        if "headache" in text_lower or "migraine" in text_lower or "head pain" in text_lower:
            if "Headache" in graph_set and "Headache" not in matched:
                matched.append("Headache")

        if "cold" in text_lower or "sneezing" in text_lower or "runny nose" in text_lower:
            if "Cough" in graph_set and "Cough" not in matched:
                matched.append("Cough")

        if "rash" in text_lower or "itch" in text_lower or "skin" in text_lower:
            if "Acne" in graph_set and "Acne" not in matched:
                matched.append("Acne")

        if "back pain" in text_lower or "backache" in text_lower:
            if "Joint Pain" in graph_set and "Joint Pain" not in matched:
                matched.append("Joint Pain")

        if "period" in text_lower or "menstrual" in text_lower or "pcos" in text_lower:
            if "PCOS" in graph_set and "PCOS" not in matched:
                matched.append("PCOS")

        matched = sorted(set(matched))

        severity_level = self.assess_severity(matched or raw_symptoms, severity_hints)

        return {
            "raw_symptoms": raw_symptoms,
            "matched_symptoms": matched,
            "unmatched_symptoms": unmatched,
            "severity_hints": severity_hints,
            "language_detected": language_detected,
            "severity_level": severity_level,
        }


_extractor: SymptomExtractor | None = None


def get_extractor() -> SymptomExtractor:
    global _extractor
    if _extractor is None:
        _extractor = SymptomExtractor()
    return _extractor

