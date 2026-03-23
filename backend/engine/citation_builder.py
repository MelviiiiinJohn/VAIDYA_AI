"""
Ayurvedic Intelligence System — Citation Builder
─────────────────────────────────────────────────
Builds citations from graph sources and supporting semantic chunks.
Also computes an overall confidence level based on source coverage.
"""

from __future__ import annotations

from typing import Any

from engine.graph_store import query_herb_sources


class CitationBuilder:
    def build_citations(self, herbs: list[dict[str, Any]], chunks: list[dict[str, Any]] | list[Any]) -> dict[str, Any]:
        """
        Args:
            herbs: list of herb dicts (each must contain herb_name)
            chunks: semantic chunks (dicts or objects with text/source fields)

        Returns:
            {
              "citations": [ {source_type, title, passage, chapter?, year?, doi?}, ... ],
              "confidence": "high|moderate|low",
              "uncertainty": "..."
            }
        """
        citations: list[dict[str, Any]] = []
        used_passages: set[str] = set()

        # Flatten chunk text for simple linking
        chunk_texts: list[str] = []
        for c in chunks or []:
            if isinstance(c, dict):
                t = c.get("text") or ""
            else:
                t = getattr(c, "text", "") or ""
            if isinstance(t, str) and t.strip():
                chunk_texts.append(t.strip())

        total_sources: int = 0
        classical_sources: int = 0
        modern_sources: int = 0

        for herb in herbs or []:
            herb_name = str(herb.get("herb_name") or herb.get("name") or "").strip()
            if not herb_name:
                continue

            sources = query_herb_sources(herb_name)
            total_sources += len(sources)
            for s in sources:
                stype = (s.get("source_type") or "classical").lower()
                if stype == "modern":
                    modern_sources += 1
                else:
                    classical_sources += 1

                # Choose a unique supporting passage: top chunks mentioning herb
                passage = ""
                hn = herb_name.lower()
                
                # Filter match and sort by herb name frequency
                available_matches = []
                for txt in chunk_texts:
                    count = txt.lower().count(hn)
                    if count > 0:
                        # Basic cleanup
                        raw = txt[:500]
                        if "```" in raw or "detected as" in raw or "→" in raw:
                            continue
                        available_matches.append((count, raw))
                
                # Sort by count descending
                available_matches.sort(key=lambda x: x[0], reverse=True)
                
                # Pick the first one not in used_passages
                for _, raw_txt in available_matches:
                    if raw_txt not in used_passages:
                        passage = raw_txt
                        used_passages.add(raw_txt)
                        break

                citations.append(
                    {
                        "source_type": "modern" if stype == "modern" else "classical",
                        "title": s.get("title", ""),
                        "chapter": s.get("chapter", ""),
                        "year": s.get("year", ""),
                        "doi": s.get("doi", ""),
                        "passage": passage,
                    }
                )

        # Confidence rules
        confidence = "low"
        if total_sources >= 3 and (classical_sources + modern_sources) >= 3:
            confidence = "high"
        elif total_sources >= 1:
            confidence = "moderate"

        uncertainty = ""
        if classical_sources >= 2 and modern_sources == 0:
            uncertainty = (
                f"{classical_sources} classical references, no modern clinical trials — "
                "treat with appropriate caution."
            )
        elif total_sources == 0:
            uncertainty = "No direct sources found in the graph — treat with appropriate caution."
        else:
            uncertainty = ""

        # Deduplicate by title
        seen: set[str] = set()
        deduped: list[dict[str, Any]] = []
        for c in citations:
            key = c.get("title", "")
            if key not in seen:
                seen.add(key)
                deduped.append(c)
        citations = deduped

        return {
            "citations": citations,
            "confidence": confidence,
            "uncertainty": uncertainty,
        }


_builder: CitationBuilder | None = None


def get_builder() -> CitationBuilder:
    global _builder
    if _builder is None:
        _builder = CitationBuilder()
    return _builder

