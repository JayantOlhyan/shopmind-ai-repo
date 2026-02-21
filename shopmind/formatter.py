"""Format raw research dicts into ResearchResponse objects."""
from __future__ import annotations

from shopmind.models import FindingItem, ResearchMode, ResearchResponse


class ReportFormatter:

    def format(self, query: str, mode: ResearchMode, raw: dict) -> ResearchResponse:
        findings = [
            FindingItem(
                title=f.get("title", ""),
                detail=f.get("detail", ""),
                source=f.get("source"),
                confidence=f.get("confidence"),
            )
            for f in raw.get("findings", [])
        ]

        return ResearchResponse(
            query=query,
            mode=mode,
            success=True,
            summary=raw.get("summary", ""),
            findings=findings,
            recommendations=raw.get("recommendations", []),
            sources=raw.get("sources", []),
            confidence_score=raw.get("confidence_score", 0.0),
        )
