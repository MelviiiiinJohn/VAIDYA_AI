from __future__ import annotations

import re
from functools import lru_cache

from engine.paper_repository import load_taxonomy


_MANUAL_SYMPTOM_ALIASES: dict[str, list[str]] = {
    "anxiety": [
        "anxiety", "anxious", "panic", "panicky", "nervous", "restless", "stressed",
        "stress", "on edge",
    ],
    "insomnia": [
        "insomnia", "sleepless", "sleeplessness", "sleepless night", "sleepless nights",
        "cannot sleep", "can't sleep", "cant sleep", "trouble sleeping", "poor sleep",
        "awake all night", "no sleep", "difficulty sleeping", "unable to sleep",
        "unable to fall asleep", "cannot fall asleep", "can't fall asleep", "cant fall asleep",
        "sleep issue", "sleep issues", "sleep problem", "sleep problems", "sleeping badly",
        "broken sleep", "disturbed sleep", "wakeful", "waking up often", "keep waking up",
    ],
    "dry skin": ["dry skin", "flaky skin", "rough skin", "parched skin", "skin dryness"],
    "constipation": [
        "constipation", "constipated", "hard stool", "hard stools", "can t poop",
        "can't poop", "not passing stool", "difficulty passing stool",
    ],
    "joint pain": [
        "joint pain", "joint pains", "pain in joints", "joints hurt", "joint ache", "joint aches",
        "joint stiffness", "stiff joints", "aching joints", "painful joints", "arthralgia",
        "knee pain", "knees hurt", "knee hurts", "pain in knee", "pain in knees", "aching knees",
        "elbow pain", "ankle pain", "wrist pain", "shoulder pain", "hip pain", "finger joint pain",
        "knuckle pain", "toe joint pain", "body ache", "body aches", "body pain", "muscle ache",
        "muscle aches", "limb pain", "aching limbs",
    ],
    "kidney stones": ["kidney stones", "kidney stone", "renal stone", "renal stones"],
    "bloating": ["bloating", "bloated", "stomach bloating", "abdominal bloating", "distended stomach", "gassy"],
    "gas": ["gas", "flatulence", "passing gas", "gas problem", "gassiness"],
    "poor memory": [
        "poor memory", "memory issues", "memory problem", "memory problems", "forgetful",
        "forgetfulness", "bad memory", "weak memory", "memory loss",
    ],
    "arthritis": ["arthritis", "arthritic", "osteoarthritis", "rheumatoid arthritis", "ra", "oa"],
    "acidity": ["acidity", "acidic stomach", "sour stomach", "acidic feeling"],
    "skin rashes": ["skin rash", "skin rashes", "rash", "rashes", "skin eruption", "itchy rash"],
    "headache": ["headache", "head pain", "migraine", "head ache"],
    "nausea": ["nausea", "queasy", "vomiting", "vomit", "morning sickness", "feeling sick"],
    "dizziness": ["dizziness", "dizzy", "lightheaded", "light headed", "vertigo"],
    "abdominal pain": ["abdominal pain", "stomach pain", "tummy ache", "stomach ache", "abdomen pain", "belly pain"],
    "excessive heat": ["excessive heat", "body heat", "feeling hot", "heat in body", "overheating"],
    "anger": ["anger", "angry", "irritability", "irritable"],
    "inflammation": ["inflammation", "inflamed", "swollen inflamed", "swelling and inflammation"],
    "urinary pain": ["urinary pain", "pain while urinating", "painful urination", "pain in urine", "dysuria"],
    "burning urination": ["burning urination", "burning urine", "urine burning", "burning while urinating"],
    "acne": ["acne", "pimple", "pimples", "breakout", "breakouts", "zits"],
    "eczema": ["eczema", "atopic dermatitis"],
    "psoriasis": ["psoriasis", "psoriatic skin"],
    "hair loss": ["hair loss", "hair fall", "hairfall", "hair shedding", "shedding hair"],
    "acid reflux": ["acid reflux", "reflux", "sour reflux", "regurgitation"],
    "heartburn": ["heartburn", "burning chest after food", "chest burning after food"],
    "mood swings": ["mood swings", "mood swing", "emotional swings"],
    "fever": ["fever", "high temperature", "temperature", "pyrexia", "feverish"],
    "lethargy": ["lethargy", "lethargic", "low energy", "slowed down"],
    "weight gain": ["weight gain", "gaining weight", "putting on weight"],
    "congestion": ["congestion", "blocked nose", "stuffy nose", "nasal congestion"],
    "excessive mucus": ["excessive mucus", "too much mucus", "phlegm", "mucus buildup"],
    "sluggish digestion": ["sluggish digestion", "slow digestion", "food sits heavy", "heavy digestion"],
    "urinary issues": ["urinary issues", "urinary problem", "urine issue", "frequent urination", "urination issues"],
    "dandruff": ["dandruff", "flaky scalp"],
    "poor appetite": ["poor appetite", "low appetite", "no appetite", "loss of appetite"],
    "brain fog": [
        "brain fog", "foggy", "mental fog", "cannot focus", "can't focus", "cant focus",
        "poor focus", "unable to focus", "foggy thinking", "mind feels foggy",
    ],
    "depression": ["depression", "depressed", "low mood", "feeling down"],
    "fatigue": ["fatigue", "tired", "tierd", "tiredness", "exhausted", "sluggish", "weak", "weakness", "drained"],
    "cough": ["cough", "coughing", "persistent cough", "dry cough", "wet cough"],
}

_REGEX_SYMPTOM_PATTERNS: dict[str, list[str]] = {
    "joint pain": [
        r"\b(?:pain|ache|aching|stiff(?:ness)?|hurts?)\s+(?:in\s+)?(?:my\s+)?(?:left\s+|right\s+|both\s+)?(?:knee|knees|elbow|elbows|ankle|ankles|wrist|wrists|shoulder|shoulders|hip|hips|knuckle|knuckles|finger joints?|toe joints?)\b",
        r"\b(?:knee|knees|elbow|elbows|ankle|ankles|wrist|wrists|shoulder|shoulders|hip|hips|knuckle|knuckles|finger joints?|toe joints?)\s+(?:pain|ache|aches|aching|hurt|hurts|stiff(?:ness)?)\b",
        r"\b(?:body|muscle|limb)s?\s+(?:pain|ache|aches|aching)\b",
    ],
    "insomnia": [
        r"\b(?:cannot|can t|cant|unable to)\s+(?:sleep|fall asleep)\b",
        r"\b(?:trouble|difficulty)\s+sleeping\b",
        r"\b(?:keep|keeps)\s+waking\s+up\b",
        r"\bwaking\s+up\s+often\b",
    ],
    "poor memory": [
        r"\bmemory\s+(?:issues?|problems?|loss)\b",
        r"\bforget(?:ful|fulness)\b",
    ],
    "brain fog": [
        r"\bbrain fog\b",
        r"\bfoggy\s+(?:mind|thinking)\b",
        r"\b(?:cannot|can t|cant|unable to)\s+focus\b",
    ],
}


def _normalise_text(text: str) -> str:
    normalised = text.lower()
    normalised = normalised.replace("’", "'")
    normalised = re.sub(r"[^a-z0-9\s']", " ", normalised)
    normalised = normalised.replace("'", " ")
    normalised = re.sub(r"\s+", " ", normalised).strip()
    return f" {normalised} " if normalised else " "


def _contains_alias(normalised_text: str, alias: str) -> bool:
    alias_text = _normalise_text(alias).strip()
    return bool(alias_text) and f" {alias_text} " in normalised_text


def _pluralise_last_token(value: str) -> str:
    parts = value.split()
    if not parts:
        return value
    last = parts[-1]
    if last.endswith("s"):
        return value
    parts[-1] = f"{last}s"
    return " ".join(parts)


def _generate_generic_aliases(canonical: str) -> set[str]:
    aliases = {canonical}
    aliases.add(_pluralise_last_token(canonical))
    if canonical.endswith(" pain"):
        stem = canonical[: -len(" pain")].strip()
        if stem:
            aliases.update(
                {
                    f"{stem} ache",
                    f"{stem} aches",
                    f"pain in {stem}",
                }
            )
    return {alias.strip() for alias in aliases if alias.strip()}


@lru_cache(maxsize=1)
def _get_symptom_aliases() -> dict[str, list[str]]:
    alias_map: dict[str, set[str]] = {}

    for symptom in load_taxonomy().get("symptoms", []):
        canonical = str(symptom.get("name", "")).strip().lower()
        if not canonical:
            continue
        alias_map.setdefault(canonical, set()).update(_generate_generic_aliases(canonical))

    for canonical, aliases in _MANUAL_SYMPTOM_ALIASES.items():
        alias_map.setdefault(canonical, set()).update(_generate_generic_aliases(canonical))
        alias_map[canonical].update(str(alias).strip().lower() for alias in aliases if str(alias).strip())

    return {
        canonical: sorted(alias_set)
        for canonical, alias_set in alias_map.items()
    }


def _matches_regex_alias(canonical: str, normalised_text: str) -> bool:
    core_text = normalised_text.strip()
    return any(
        re.search(pattern, core_text)
        for pattern in _REGEX_SYMPTOM_PATTERNS.get(canonical, [])
    )


def canonicalise_symptom_label(label: str) -> str:
    normalised_label = _normalise_text(label)
    for canonical, aliases in _get_symptom_aliases().items():
        if _matches_regex_alias(canonical, normalised_label):
            return canonical
        if _contains_alias(normalised_label, canonical):
            return canonical
        for alias in aliases:
            if _contains_alias(normalised_label, alias):
                return canonical
    return label.strip().lower()


def canonicalise_symptom_list(values: list[str]) -> list[str]:
    canonical: list[str] = []
    seen: set[str] = set()
    for value in values:
        normalised = canonicalise_symptom_label(value)
        if not normalised:
            continue
        if normalised in seen:
            continue
        seen.add(normalised)
        canonical.append(normalised)
    return canonical


def extract_canonical_symptoms(text: str) -> list[str]:
    normalised_text = _normalise_text(text)
    found: list[str] = []
    for canonical, aliases in _get_symptom_aliases().items():
        if _matches_regex_alias(canonical, normalised_text):
            found.append(canonical)
            continue
        candidates = [canonical, *aliases]
        if any(_contains_alias(normalised_text, candidate) for candidate in candidates):
            found.append(canonical)
    return canonicalise_symptom_list(found)


def augment_query_with_symptoms(text: str, symptoms: list[str]) -> str:
    clean_text = str(text or "").strip()
    canonical = canonicalise_symptom_list(symptoms)
    if not canonical:
        return clean_text
    suffix = "Canonical symptoms: " + ", ".join(canonical)
    return f"{clean_text}\n{suffix}".strip()
