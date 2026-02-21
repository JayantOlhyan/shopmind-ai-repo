"""
ShopMind AI — FastAPI Gateway
Endpoints: /research, /preferences, /health
"""
from __future__ import annotations

import os
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from shopmind.agent import ShopMindAgent
from shopmind.models import ResearchRequest, ResearchResponse, UserPreferences

agent: ShopMindAgent | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global agent
    agent = ShopMindAgent()
    yield
    agent = None


app = FastAPI(
    title="ShopMind AI",
    description="E-Commerce Intelligence Research Agent",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "agent": "ShopMind AI v1.0"}


# ── Research ──────────────────────────────────────────────────────────────

@app.post("/research", response_model=ResearchResponse)
async def research(req: ResearchRequest) -> ResearchResponse:
    """
    Run a Quick (<2min) or Deep (<10min) e-commerce research query.

    Example body:
    ```json
    {
      "query": "Why is our wireless earbuds SKU underperforming on Amazon?",
      "mode": "deep",
      "user_id": "pm_alice"
    }
    ```
    """
    if not agent:
        raise HTTPException(503, "Agent not initialised")

    if not req.session_id:
        req.session_id = str(uuid.uuid4())

    try:
        response = agent.run(req)
        return response
    except Exception as exc:
        raise HTTPException(500, f"Research failed: {exc}")


# ── Preferences ───────────────────────────────────────────────────────────

@app.post("/preferences")
async def set_preferences(prefs: UserPreferences):
    """Store or update user KPIs, marketplaces, and category preferences."""
    if not agent:
        raise HTTPException(503, "Agent not initialised")
    agent.memory.store_preferences(prefs)
    return {"status": "saved", "user_id": prefs.user_id}


@app.get("/preferences/{user_id}")
async def get_preferences(user_id: str):
    """Fetch stored preferences for a user."""
    if not agent:
        raise HTTPException(503, "Agent not initialised")
    prefs = agent.memory.get_preferences(user_id)
    if not prefs:
        raise HTTPException(404, "No preferences found for this user")
    return prefs
