"""Pydantic models for ShopMind AI."""
from __future__ import annotations
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class ResearchMode(str, Enum):
    QUICK = "quick"   # < 2 min
    DEEP  = "deep"    # < 10 min


class ResearchRequest(BaseModel):
    query:   str
    mode:    ResearchMode = ResearchMode.QUICK
    user_id: str = "default"
    session_id: str | None = None


class FindingItem(BaseModel):
    title:  str
    detail: str
    source: str | None = None
    confidence: float | None = None


class ResearchResponse(BaseModel):
    query:            str
    mode:             ResearchMode = ResearchMode.QUICK
    success:          bool = True
    summary:          str = ""
    findings:         list[FindingItem] = Field(default_factory=list)
    recommendations:  list[str] = Field(default_factory=list)
    sources:          list[str] = Field(default_factory=list)
    confidence_score: float = 0.0
    tokens_used:      int = 0
    cost_usd:         float = 0.0
    latency_seconds:  float = 0.0
    error:            str | None = None

    class Config:
        use_enum_values = True


class UserPreferences(BaseModel):
    """Stored per user in Qdrant."""
    user_id:     str
    kpis:        list[str] = Field(default_factory=list)          # GMV, CAC, LTV
    marketplaces: list[str] = Field(default_factory=list)         # Amazon, Flipkart
    categories:  list[str] = Field(default_factory=list)          # Electronics
    goal:        str = "growth"                                    # growth|retention|profit
    prefer_mode: ResearchMode = ResearchMode.QUICK
