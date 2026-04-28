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
from engine.symptom_normalizer import canonicalise_symptom_list, extract_canonical_symptoms

logger = logging.getLogger(__name__)


def _normalise_symptom(s: str) -> str:
    s = re.sub(r"[\(\)\[\]\{\}]", " ", s)
    s = re.sub(r"[^a-zA-Z0-9\s\-]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _find_graph_symptom(graph_symptoms: list[str], *candidates: str) -> str | None:
    graph_lookup = {item.lower(): item for item in graph_symptoms}
    for candidate in candidates:
        found = graph_lookup.get(candidate.lower())
        if found:
            return found
    return None


def _add_if_present(graph_symptoms: list[str], matched: list[str], *candidates: str) -> None:
    found = _find_graph_symptom(graph_symptoms, *candidates)
    if found and found not in matched:
        matched.append(found)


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
        raw_symptoms = canonicalise_symptom_list(raw_symptoms)
        raw_symptoms = canonicalise_symptom_list([
            *raw_symptoms,
            *extract_canonical_symptoms(text),
        ])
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
        for canonical in extract_canonical_symptoms(text):
            _add_if_present(graph_symptoms, matched, canonical)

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

