"""
ShopMind AI — E-Commerce Intelligence Research Agent
Core Orchestrator using LangGraph
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from langgraph.graph import END, START, StateGraph

from shopmind.memory import MemoryStore
from shopmind.researcher import EcomResearcher
from shopmind.formatter import ReportFormatter
from shopmind.models import ResearchRequest, ResearchResponse, ResearchMode
from shopmind.cost_tracker import CostTracker


class AgentState(dict):
    """Typed LangGraph state."""
    request: ResearchRequest
    clarified_query: str
    raw_research: dict
    response: ResearchResponse
    error: str | None


class ShopMindAgent:
    """
    Main agent orchestrator.
    Nodes: clarify → retrieve_memory → research → format → store_memory
    """

    def __init__(self):
        self.memory = MemoryStore()
        self.researcher = EcomResearcher()
        self.formatter = ReportFormatter()
        self.cost_tracker = CostTracker()
        self.graph = self._build_graph()

    # ── Graph Construction ──────────────────────────────────────────────

    def _build_graph(self) -> Any:
        g = StateGraph(AgentState)

        g.add_node("clarify",         self._node_clarify)
        g.add_node("retrieve_memory", self._node_retrieve_memory)
        g.add_node("research",        self._node_research)
        g.add_node("format",          self._node_format)
        g.add_node("store_memory",    self._node_store_memory)

        g.add_edge(START,           "clarify")
        g.add_edge("clarify",       "retrieve_memory")
        g.add_edge("retrieve_memory", "research")
        g.add_edge("research",      "format")
        g.add_edge("format",        "store_memory")
        g.add_edge("store_memory",  END)

        return g.compile()

    # ── Nodes ────────────────────────────────────────────────────────────

    def _node_clarify(self, state: AgentState) -> AgentState:
        """Rewrite query for clarity; ask follow-up if ambiguous."""
        req: ResearchRequest = state["request"]
        clarified = self.researcher.clarify_query(req.query, req.user_id)
        state["clarified_query"] = clarified
        return state

    def _node_retrieve_memory(self, state: AgentState) -> AgentState:
        """Pull relevant past context from Qdrant."""
        req: ResearchRequest = state["request"]
        context = self.memory.retrieve(req.user_id, state["clarified_query"])
        state["memory_context"] = context
        return state

    def _node_research(self, state: AgentState) -> AgentState:
        """Run quick or deep research based on mode."""
        req: ResearchRequest = state["request"]
        try:
            if req.mode == ResearchMode.QUICK:
                result = self.researcher.quick_research(
                    state["clarified_query"],
                    state.get("memory_context", {}),
                )
            else:
                result = self.researcher.deep_research(
                    state["clarified_query"],
                    state.get("memory_context", {}),
                )
            state["raw_research"] = result
            state["error"] = None
        except Exception as exc:
            state["raw_research"] = {}
            state["error"] = str(exc)
        return state

    def _node_format(self, state: AgentState) -> AgentState:
        """Format raw research into structured report."""
        req: ResearchRequest = state["request"]
        if state.get("error"):
            state["response"] = ResearchResponse(
                query=req.query,
                mode=req.mode,
                success=False,
                error=state["error"],
            )
        else:
            state["response"] = self.formatter.format(
                query=req.query,
                mode=req.mode,
                raw=state["raw_research"],
            )
        return state

    def _node_store_memory(self, state: AgentState) -> AgentState:
        """Persist result to Qdrant for future sessions."""
        req: ResearchRequest = state["request"]
        if state["response"].success:
            self.memory.store(
                user_id=req.user_id,
                query=state["clarified_query"],
                response=state["response"],
            )
        return state

    # ── Public API ───────────────────────────────────────────────────────

    def run(self, request: ResearchRequest) -> ResearchResponse:
        t0 = time.time()
        final_state = self.graph.invoke({"request": request, "error": None})
        response: ResearchResponse = final_state["response"]
        response.latency_seconds = round(time.time() - t0, 2)
        response.cost_usd = self.cost_tracker.get_and_reset()
        return response
