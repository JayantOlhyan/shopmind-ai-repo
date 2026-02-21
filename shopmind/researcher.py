"""
EcomResearcher — uses Claude Sonnet 4.6 + Tavily web search
to produce quick and deep e-commerce research reports.
"""
from __future__ import annotations

import json
import os
from typing import Any

from anthropic import Anthropic

QUICK_SYSTEM = """You are ShopMind AI, an expert e-commerce intelligence analyst.
For QUICK queries: deliver concise, high-signal answers in ≤ 5 bullet points.
Always include: top insight, confidence level (%), data source.
Be direct. No fluff. Output JSON matching the schema below."""

DEEP_SYSTEM = """You are ShopMind AI, a senior e-commerce research strategist.
For DEEP queries: produce a thorough multi-source analysis.
Include: executive summary, key findings (5-10), competitive context, risks,
recommendations, and confidence-weighted conclusions.
Cite sources where possible. Output JSON matching the schema below."""

RESPONSE_SCHEMA = """{
  "summary": "2-3 sentence executive summary",
  "findings": [
    {"title": "...", "detail": "...", "source": "...", "confidence": 0.87}
  ],
  "recommendations": ["Action 1", "Action 2"],
  "sources": ["source1", "source2"],
  "confidence_score": 0.85
}"""


class EcomResearcher:

    def __init__(self):
        self.client = Anthropic()
        self.model = "claude-sonnet-4-6"
        self.search_enabled = os.getenv("TAVILY_API_KEY") is not None
        if self.search_enabled:
            from tavily import TavilyClient
            self.tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

    # ── Query Clarification ───────────────────────────────────────────────

    def clarify_query(self, query: str, user_id: str) -> str:
        """Rewrite vague queries to be more specific and actionable."""
        msg = self.client.messages.create(
            model=self.model,
            max_tokens=200,
            system="Rewrite the user's e-commerce research query to be specific and actionable. Return only the rewritten query, nothing else.",
            messages=[{"role": "user", "content": query}],
        )
        return msg.content[0].text.strip()

    # ── Quick Research ────────────────────────────────────────────────────

    def quick_research(self, query: str, memory_ctx: dict) -> dict:
        context = self._build_context(query, memory_ctx, max_results=3)
        prompt = f"""Query: {query}

Available context:
{context}

Respond in JSON following this schema:
{RESPONSE_SCHEMA}"""

        msg = self.client.messages.create(
            model=self.model,
            max_tokens=1500,
            system=QUICK_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        return self._parse_json(msg.content[0].text)

    # ── Deep Research ─────────────────────────────────────────────────────

    def deep_research(self, query: str, memory_ctx: dict) -> dict:
        # Step 1: Generate sub-questions
        sub_qs = self._generate_sub_questions(query)

        # Step 2: Research each sub-question
        all_context = []
        for sq in sub_qs[:4]:  # cap at 4 sub-questions for cost control
            ctx = self._build_context(sq, memory_ctx, max_results=5)
            all_context.append(f"### Sub-question: {sq}\n{ctx}")

        combined = "\n\n".join(all_context)

        prompt = f"""Main Research Query: {query}

Multi-source context gathered:
{combined}

Past user context:
{json.dumps(memory_ctx.get("preferences", {}), indent=2)}

Produce a comprehensive deep analysis. Respond in JSON:
{RESPONSE_SCHEMA}"""

        msg = self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            system=DEEP_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        return self._parse_json(msg.content[0].text)

    # ── Helpers ───────────────────────────────────────────────────────────

    def _generate_sub_questions(self, query: str) -> list[str]:
        msg = self.client.messages.create(
            model=self.model,
            max_tokens=300,
            system="Generate 4 specific sub-questions for deep e-commerce research. Return as JSON array of strings.",
            messages=[{"role": "user", "content": f"Main query: {query}"}],
        )
        try:
            return json.loads(msg.content[0].text)
        except Exception:
            return [query]

    def _build_context(self, query: str, memory_ctx: dict, max_results: int = 3) -> str:
        parts = []

        # Web search context
        if self.search_enabled:
            try:
                results = self.tavily.search(query, max_results=max_results)
                for r in results.get("results", []):
                    parts.append(f"[{r.get('url','')}] {r.get('content','')[:400]}")
            except Exception as e:
                parts.append(f"[Web search unavailable: {e}]")

        # Memory context
        past = memory_ctx.get("past_queries", [])
        if past:
            parts.append("Past research context:")
            for p in past[:2]:
                parts.append(f"  - {p.get('query','')}: {p.get('summary','')}")

        return "\n".join(parts) or "No external context available."

    def _parse_json(self, text: str) -> dict:
        """Robustly extract JSON from LLM response."""
        text = text.strip()
        # Strip markdown code fences
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Graceful fallback
            return {
                "summary": text[:300],
                "findings": [],
                "recommendations": [],
                "sources": [],
                "confidence_score": 0.5,
            }
