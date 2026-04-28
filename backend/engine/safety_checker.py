"""
Ayurvedic Intelligence System — Safety Checker
──────────────────────────────────────────────
Performs basic safety checks:
- Immediate escalation for severe symptom severity
- Flags herbs contraindicated for user's conditions
- Applies optional age-based herb filtering using herb metadata
"""

from __future__ import annotations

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


class SafetyChecker:
    def check(
        self,
        herbs: list[dict[str, Any]],
        user_conditions: list[str],
        severity_level: str,
        age: int | None = None,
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
            }

        conds = {c.strip().lower() for c in (user_conditions or []) if c and c.strip()}
        age_group = _to_age_group(age)

        safe_herbs: list[dict[str, Any]] = []
        flagged_herbs: list[str] = []
        warnings: list[str] = []
        age_warnings: list[str] = []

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
                warnings.append(
                    f"{name} may be contraindicated for: {', '.join(h.title() for h in hit)}"
                )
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
                    warnings.append(
                        f"{name} is not recommended for the {age_group} age group."
                    )
                    continue

                if age_group in cautioned_age_groups:
                    note = (
                        f"{name} should be used with caution in the {age_group} age group."
                    )
                    if age_notes:
                        note = f"{note} {age_notes}"
                    age_warnings.append(note)

            safe_herbs.append(herb)

        safe = len(flagged_herbs) == 0
        message_parts: list[str] = []

        if safe:
            message_parts.append("No contraindications detected for the provided conditions.")
        else:
            message_parts.append(
                "Some herbs may be unsafe given your conditions or age. Review warnings and consult a clinician if unsure."
            )

        if age_group:
            if age_warnings:
                message_parts.append("Age-based cautions applied: " + " ".join(age_warnings))
            else:
                message_parts.append(
                    f"Age-based screening applied for the {age_group} group."
                )
        else:
            message_parts.append("Age-specific filtering was not applied because age was not provided.")

        return {
            "safe": safe,
            "escalate": False,
            "flagged_herbs": flagged_herbs,
            "warnings": warnings + age_warnings,
            "safe_herbs": safe_herbs,
            "message": " ".join(part for part in message_parts if part).strip(),
        }


_checker: SafetyChecker | None = None


def get_checker() -> SafetyChecker:
    global _checker
    if _checker is None:
        _checker = SafetyChecker()
    return _checker
