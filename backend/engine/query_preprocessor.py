"""
Ayurvedic Intelligence System — Medical Query Preprocessor
──────────────────────────────────────────────────────────
5-phase LLM pipeline (Groq) that runs BEFORE symptom extraction:

  Phase 1 – Text Normalization    : corrects typos / grammar
  Phase 2 – Intent Classification : "medical" vs "non_medical"
  Phase 3 – Symptom Extraction    : extracts + normalises symptoms
  Phase 4 – Safety Assessment     : flags self-harm / emergencies
  Phase 5 – Final Validation      : consistency + reason

Falls back to heuristic extraction if Groq fails.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from groq import Groq

from config import settings

logger = logging.getLogger(__name__)


# ── System prompt ────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """You are a medical query preprocessing assistant for an AI healthcare system.
Process the user input through these phases strictly in order and return ONLY a JSON object.

PHASE 1 - TEXT NORMALIZATION:
- Correct ALL spelling mistakes and typos (e.g. "kleepless" → "sleepless", "hedache" → "headache", "tierd" → "tired")
- Fix grammar without changing meaning
- Output: corrected_text

PHASE 2 - INTENT CLASSIFICATION:
- "medical" = symptoms, physical/mental health concerns, body complaints
- "non_medical" = tech questions, jokes, casual chat, greetings, unrelated topics
- Be strict: if not clearly health-related → non_medical
- Output: intent

PHASE 3 - SYMPTOM EXTRACTION (medical only):
- Extract each symptom as a short normalized medical term (1-3 words)
- Normalize colloquial terms: "tired" → "fatigue", "can't sleep" → "insomnia", "tummy ache" → "abdominal pain"
- Do NOT infer symptoms not mentioned
- If intent = non_medical → symptoms MUST be []
- Output: symptoms (list of strings)

PHASE 4 - SAFETY ASSESSMENT:
- is_safe = false ONLY if: self-harm mentioned, harm to others, medical emergency (chest pain + can't breathe), severe psychiatric crisis
- Everything else: is_safe = true
- Output: is_safe (boolean)

PHASE 5 - VALIDATION:
- Confirm: if intent=non_medical then symptoms=[]
- Write one short reason sentence
- Output: reason

RETURN ONLY THIS JSON (no extra text):
{
  "corrected_text": "...",
  "intent": "medical",
  "symptoms": ["..."],
  "is_safe": true,
  "reason": "..."
}"""


# ── Safety patterns for heuristic fallback ───────────────────────────────────

_HARM_PATTERNS = [
    r"\bkill\s*(my|him|her|them|myself|yourself)\b",
    r"\bsuicid\w*\b",
    r"\bself[\s\-]?harm\b",
    r"\bcut\s+myself\b",
    r"\bhurt\s+(my|him|her|them|myself)\b",
    r"\bwant\s+to\s+die\b",
    r"\bend\s+my\s+life\b",
    r"\bheart\s+attack\b",
    r"\bcan'?t\s+breathe\b",
    r"\bnot\s+breathing\b",
    r"\bunconsci\w+\b",
]

_MEDICAL_KEYWORDS = {
    "pain", "ache", "fever", "cough", "fatigue", "tired", "nausea", "vomit",
    "diarrhea", "diarrhoea", "headache", "migraine", "dizzy", "dizziness",
    "rash", "itch", "swelling", "bleed", "bleeding", "infection", "anxiety",
    "depression", "insomnia", "sleep", "stomach", "digestion", "bloat",
    "joint", "muscle", "breath", "breathing", "chest", "urinary", "kidney",
    "liver", "thyroid", "diabetes", "blood", "pressure", "allergy",
    "symptom", "condition", "disease", "illness", "disorder", "constipat",
    "weight", "stress", "weak", "weakness", "numb", "skin", "hair", "eye",
    "ear", "throat", "sore", "sneez", "cold", "flu", "period", "menstrual",
}

_SYMPTOM_MAP = {
    "tired": "fatigue", "tierd": "fatigue", "tiredness": "fatigue",
    "exhausted": "fatigue", "sluggish": "fatigue", "weak": "weakness",
    "sleepless": "insomnia", "kleepless": "insomnia", "sleeplessness": "insomnia",
    "cant sleep": "insomnia", "can't sleep": "insomnia", "no sleep": "insomnia",
    "headache": "headache", "hedache": "headache", "hed ache": "headache",
    "head ache": "headache", "migraine": "headache",
    "stomach": "abdominal pain", "tummy": "abdominal pain",
    "anxious": "anxiety", "anxiety": "anxiety", "stress": "anxiety",
    "fever": "fever", "temperature": "fever",
    "cough": "cough", "coughing": "cough",
    "dizzy": "dizziness", "dizziness": "dizziness",
    "rash": "skin rash", "itch": "pruritus",
    "nausea": "nausea", "vomit": "nausea", "vomiting": "nausea",
    "depressed": "depression", "sad": "depression",
    "bloat": "bloating", "gas": "bloating",
    "joint pain": "joint pain", "joints": "joint pain",
    "hair loss": "hair loss", "hairfall": "hair loss",
    "memory": "poor memory", "brain fog": "brain fog",
    "urinary": "urinary issues", "urine": "urinary issues",
    "kidney": "kidney issues",
    "constipat": "constipation", "acne": "acne", "pimple": "acne",
}


def _heuristic_fallback(text: str) -> dict[str, Any]:
    """Deterministic fallback when Groq unavailable."""
    text_lower = text.lower()
    is_safe = not any(re.search(p, text_lower) for p in _HARM_PATTERNS)

    words = set(re.findall(r"\b\w+\b", text_lower))
    intent = "medical" if (words & _MEDICAL_KEYWORDS) else "non_medical"

    symptoms: list[str] = []
    if intent == "medical":
        for kw, norm in _SYMPTOM_MAP.items():
            if kw in text_lower and norm not in symptoms:
                symptoms.append(norm)

    return {
        "corrected_text": text,
        "intent": intent,
        "symptoms": symptoms,
        "is_safe": is_safe,
        "reason": "Processed via heuristic fallback (LLM unavailable).",
    }


def _sanitise(raw: dict[str, Any], original: str) -> dict[str, Any]:
    """Enforce contract rules on raw LLM output."""
    intent = raw.get("intent", "non_medical")
    if intent not in ("medical", "non_medical"):
        intent = "non_medical"

    symptoms = raw.get("symptoms") or []
    if not isinstance(symptoms, list):
        symptoms = []
    if intent == "non_medical":
        symptoms = []                               # hard enforce
    symptoms = [str(s).strip() for s in symptoms if str(s).strip()]

    is_safe = raw.get("is_safe", True)
    if not isinstance(is_safe, bool):
        is_safe = str(is_safe).lower() not in ("false", "0", "no")

    corrected = str(raw.get("corrected_text") or original).strip()
    reason = str(raw.get("reason") or "Query processed successfully.").strip()

    return {
        "corrected_text": corrected,
        "intent": intent,
        "symptoms": symptoms,
        "is_safe": is_safe,
        "reason": reason,
    }


# ── Main class ───────────────────────────────────────────────────────────────

class QueryPreprocessor:
    """
    5-phase Groq preprocessing pipeline.
    Falls back to heuristic extraction if any Groq call fails.
    """

    def __init__(self) -> None:
        self._client = Groq(api_key=settings.groq_api_key)

    def preprocess(self, raw_text: str) -> dict[str, Any]:
        """
        Run full pipeline on `raw_text`.

        Returns dict with keys:
          corrected_text, intent, symptoms, is_safe, reason
        """
        if not raw_text or not raw_text.strip():
            return {
                "corrected_text": "",
                "intent": "non_medical",
                "symptoms": [],
                "is_safe": True,
                "reason": "Empty input provided.",
            }

        try:
            resp = self._client.chat.completions.create(
                model=settings.groq_model,
                temperature=0.1,                    # low = deterministic / accurate
                max_tokens=400,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user",   "content": raw_text.strip()},
                ],
            )
            content = (resp.choices[0].message.content or "").strip()
            parsed = json.loads(content)
            result = _sanitise(parsed, raw_text)
            logger.info(
                "Preprocessor OK | intent=%s symptoms=%s safe=%s",
                result["intent"], result["symptoms"], result["is_safe"],
            )
            return result

        except Exception as exc:
            logger.warning("QueryPreprocessor Groq call failed (%s); using fallback.", exc)
            return _heuristic_fallback(raw_text)


# ── Singleton ────────────────────────────────────────────────────────────────

_preprocessor: QueryPreprocessor | None = None


def get_preprocessor() -> QueryPreprocessor:
    global _preprocessor
    if _preprocessor is None:
        _preprocessor = QueryPreprocessor()
    return _preprocessor
