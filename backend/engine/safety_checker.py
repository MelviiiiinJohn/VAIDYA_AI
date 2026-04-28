"""
Ayurvedic Intelligence System — Safety Checker
──────────────────────────────────────────────
Performs basic safety checks:
- Immediate escalation for severe symptom severity
- Flags herbs contraindicated for user's conditions
- Applies optional age-based herb filtering using herb metadata
"""

from __future__ import annotations

import re
from typing import Any


def _to_age_group(age: int | None) -> str | None:
    if age is None:
        return None
    if age < 13:
        return "child"
    if age < 18:
        return "adolescent"
    if age < 65:
        return "adult"
    return "elderly"


def _normalise_list(values: Any) -> set[str]:
    if not isinstance(values, list):
        return set()
    return {
        str(value).strip().lower()
        for value in values
        if isinstance(value, (str, int, float)) and str(value).strip()
    }


def _extract_text_age(symptom_text: str) -> int | None:
    if not symptom_text:
        return None
    match = re.search(r"\b(\d{1,3})\s*(?:years?\s*old|yrs?\s*old|yo|y/o)\b", symptom_text.lower())
    if not match:
        return None
    try:
        age = int(match.group(1))
    except (TypeError, ValueError):
        return None
    return age if 0 <= age <= 130 else None


def _detect_contradictions(
    *,
    age: int | None,
    user_conditions: list[str],
    symptom_text: str,
) -> list[str]:
    contradictions: list[str] = []
    age_group = _to_age_group(age)
    conditions = _normalise_list(user_conditions)
    text_lower = (symptom_text or "").lower()
    mentioned_age = _extract_text_age(symptom_text)

    if age is not None and mentioned_age is not None and mentioned_age != age:
        contradictions.append(
            f"Provided age {age} conflicts with the age mentioned in the text ({mentioned_age})."
        )

    pregnancy_terms = {
        "pregnancy",
        "pregnant",
        "morning sickness",
        "missed period",
    }
    if age is not None and age < 12:
        if conditions.intersection({"pregnancy", "pregnant"}):
            contradictions.append(
                "Pregnancy-related conditions conflict with the provided child age."
            )
        if any(term in text_lower for term in pregnancy_terms):
            contradictions.append(
                "Pregnancy-related symptoms conflict with the provided child age."
            )

    if age is not None and age <= 1:
        infant_only_conflicts = ("period", "menstrual", "menopause", "pregnancy")
        if any(term in text_lower for term in infant_only_conflicts):
            contradictions.append(
                "Adult reproductive symptoms conflict with the provided infant age."
            )

    if age_group == "elderly" and "teething" in text_lower:
        contradictions.append("Teething symptoms conflict with the provided elderly age.")

    return contradictions


class SafetyChecker:
    def check(
        self,
        herbs: list[dict[str, Any]],
        user_conditions: list[str],
        severity_level: str,
        age: int | None = None,
        symptom_text: str = "",
    ) -> dict[str, Any]:
        """
        Args:
            herbs: list of herb dicts
            user_conditions: list of conditions (strings)
            severity_level: mild | moderate | severe
            age: optional numeric user age
        """
        if (severity_level or "").lower() == "severe":
            return {
                "safe": False,
                "escalate": True,
                "flagged_herbs": [],
                "warnings": [],
                "safe_herbs": [],
                "message": "Please consult a doctor immediately.",
                "age_group": _to_age_group(age),
                "restrictions": [],
                "contradictions": [],
                "summary": {"allowed": 0, "blocked": 0, "review_required": 0},
            }

        conds = {c.strip().lower() for c in (user_conditions or []) if c and c.strip()}
        age_group = _to_age_group(age)
        contradictions = _detect_contradictions(
            age=age,
            user_conditions=user_conditions,
            symptom_text=symptom_text,
        )

        safe_herbs: list[dict[str, Any]] = []
        flagged_herbs: list[str] = []
        warnings: list[str] = []
        restrictions: list[dict[str, str]] = []
        summary = {"allowed": 0, "blocked": 0, "review_required": 0}

        if contradictions:
            warnings.extend(contradictions)
            return {
                "safe": False,
                "escalate": False,
                "flagged_herbs": [],
                "warnings": warnings,
                "safe_herbs": [],
                "message": (
                    "Recommendation blocked because the submitted age and symptom/condition "
                    "details contradict each other."
                ),
                "age_group": age_group,
                "restrictions": [],
                "contradictions": contradictions,
                "summary": summary,
            }

        for herb in herbs or []:
            name = str(herb.get("herb_name") or herb.get("name") or "").strip()
            contraindications = herb.get("contraindications") or []

            herb_conds: set[str] = set()
            if isinstance(contraindications, list):
                for item in contraindications:
                    if isinstance(item, str):
                        herb_conds.add(item.strip().lower())
                    elif isinstance(item, dict):
                        c = item.get("condition") or item.get("name")
                        if isinstance(c, str) and c.strip():
                            herb_conds.add(c.strip().lower())

            hit = sorted(conds.intersection(herb_conds))
            if hit:
                flagged_herbs.append(name or "unknown")
                reason = f"{name} is blocked for: {', '.join(h.title() for h in hit)}"
                warnings.append(reason)
                restrictions.append(
                    {
                        "herb": name or "unknown",
                        "status": "blocked",
                        "scope": "condition",
                        "reason": reason,
                        "age_group": age_group or "",
                    }
                )
                summary["blocked"] += 1
                continue

            if age_group:
                contraindicated_age_groups = _normalise_list(
                    herb.get("contraindicated_age_groups")
                )
                cautioned_age_groups = _normalise_list(
                    herb.get("cautioned_age_groups")
                )
                age_notes = str(herb.get("age_notes") or "").strip()

                if age_group in contraindicated_age_groups:
                    flagged_herbs.append(name or "unknown")
                    reason = f"{name} is blocked for the {age_group} age group."
                    warnings.append(reason)
                    restrictions.append(
                        {
                            "herb": name or "unknown",
                            "status": "blocked",
                            "scope": "age",
                            "reason": reason,
                            "age_group": age_group,
                        }
                    )
                    summary["blocked"] += 1
                    continue

                if age_group in cautioned_age_groups:
                    note = f"{name} requires clinician review for the {age_group} age group."
                    if age_notes:
                        note = f"{note} {age_notes}"
                    warnings.append(note)
                    restrictions.append(
                        {
                            "herb": name or "unknown",
                            "status": "review_required",
                            "scope": "age",
                            "reason": note,
                            "age_group": age_group,
                        }
                    )
                    summary["review_required"] += 1
                    continue

            safe_herbs.append(herb)
            summary["allowed"] += 1

        safe = summary["blocked"] == 0 and summary["review_required"] == 0
        message_parts: list[str] = []

        if safe:
            message_parts.append("No blocking contraindications detected for the provided conditions.")
        else:
            message_parts.append(
                "Some herbs were blocked by condition or age restrictions."
            )

        if age_group:
            if summary["blocked"] or summary["review_required"]:
                message_parts.append(
                    f"Age-group policy applied for {age_group}: "
                    f"{summary['blocked']} blocked, {summary['review_required']} review-required."
                )
            else:
                message_parts.append(
                    f"Age-group screening applied for {age_group}; no herb restrictions were triggered."
                )
        else:
            message_parts.append("Age-specific filtering was not applied because age was not provided.")

        return {
            "safe": safe,
            "escalate": False,
            "flagged_herbs": flagged_herbs,
            "warnings": warnings,
            "safe_herbs": safe_herbs,
            "message": " ".join(part for part in message_parts if part).strip(),
            "age_group": age_group,
            "restrictions": restrictions,
            "contradictions": contradictions,
            "summary": summary,
        }


_checker: SafetyChecker | None = None


def get_checker() -> SafetyChecker:
    global _checker
    if _checker is None:
        _checker = SafetyChecker()
    return _checker
