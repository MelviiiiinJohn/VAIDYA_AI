"""
Ayurvedic Intelligence System — Safety Checker
──────────────────────────────────────────────
Performs basic safety checks:
- Immediate escalation for severe symptom severity
- Flags herbs contraindicated for user's conditions
"""

from __future__ import annotations

from typing import Any


class SafetyChecker:
    def check(
        self,
        herbs: list[dict[str, Any]],
        user_conditions: list[str],
        severity_level: str,
    ) -> dict[str, Any]:
        """
        Args:
            herbs: list of herb dicts (each may include 'contraindications')
            user_conditions: list of conditions (strings)
            severity_level: mild | moderate | severe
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

        safe_herbs: list[dict[str, Any]] = []
        flagged_herbs: list[str] = []
        warnings: list[str] = []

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
            else:
                safe_herbs.append(herb)

        safe = len(flagged_herbs) == 0
        message = "No contraindications detected for the provided conditions." if safe else (
            "Some herbs may be unsafe given your conditions. Review warnings and consult a clinician if unsure."
        )

        return {
            "safe": safe,
            "escalate": False,
            "flagged_herbs": flagged_herbs,
            "warnings": warnings,
            "safe_herbs": safe_herbs,
            "message": message,
        }


_checker: SafetyChecker | None = None


def get_checker() -> SafetyChecker:
    global _checker
    if _checker is None:
        _checker = SafetyChecker()
    return _checker

