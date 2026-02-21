"""
Qdrant-backed persistent memory for ShopMind AI.
Stores user preferences, KPIs, query history, and past insights.
"""
from __future__ import annotations

import json
import os
import uuid
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    PointStruct,
    VectorParams,
    Filter,
    FieldCondition,
    MatchValue,
)
from anthropic import Anthropic

from shopmind.models import ResearchResponse, UserPreferences

COLLECTION_HISTORY    = "shopmind_history"
COLLECTION_PREFS      = "shopmind_prefs"
EMBEDDING_DIM         = 1536          # text-embedding-3-small compatible; swap as needed
TOP_K                 = 5


class MemoryStore:
    """
    Dual-collection Qdrant store:
      - shopmind_history : past queries + responses (semantic search)
      - shopmind_prefs   : user preference profiles
    """

    def __init__(self):
        url = os.getenv("QDRANT_URL", "http://localhost:6333")
        api_key = os.getenv("QDRANT_API_KEY", None)
        self.client = QdrantClient(url=url, api_key=api_key)
        self.anthropic = Anthropic()
        self._ensure_collections()

    # ── Setup ────────────────────────────────────────────────────────────

    def _ensure_collections(self):
        existing = {c.name for c in self.client.get_collections().collections}
        for name in [COLLECTION_HISTORY, COLLECTION_PREFS]:
            if name not in existing:
                self.client.create_collection(
                    collection_name=name,
                    vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
                )

    # ── Embedding ────────────────────────────────────────────────────────

    def _embed(self, text: str) -> list[float]:
        """
        Use Claude's embedding endpoint (voyage-3) or fall back to a simple
        hash-based mock for local dev without an embedding API key.
        """
        try:
            import voyageai  # pip install voyageai
            vo = voyageai.Client(api_key=os.getenv("VOYAGE_API_KEY", ""))
            result = vo.embed([text], model="voyage-3")
            return result.embeddings[0]
        except Exception:
            # Deterministic mock for dev / CI
            import hashlib, struct
            h = hashlib.sha256(text.encode()).digest()
            base = [struct.unpack("f", h[i:i+4])[0] for i in range(0, min(len(h), EMBEDDING_DIM * 4), 4)]
            # pad to EMBEDDING_DIM
            while len(base) < EMBEDDING_DIM:
                base.extend(base)
            return base[:EMBEDDING_DIM]

    # ── Store ────────────────────────────────────────────────────────────

    def store(self, user_id: str, query: str, response: ResearchResponse):
        vector = self._embed(query)
        payload = {
            "user_id":   user_id,
            "query":     query,
            "summary":   response.summary,
            "mode":      response.mode,
            "findings":  [f.dict() for f in response.findings],
            "confidence": response.confidence_score,
        }
        self.client.upsert(
            collection_name=COLLECTION_HISTORY,
            points=[PointStruct(id=str(uuid.uuid4()), vector=vector, payload=payload)],
        )

    def store_preferences(self, prefs: UserPreferences):
        vector = self._embed(f"{prefs.user_id} {' '.join(prefs.kpis)} {' '.join(prefs.categories)}")
        self.client.upsert(
            collection_name=COLLECTION_PREFS,
            points=[PointStruct(id=prefs.user_id, vector=vector, payload=prefs.dict())],
        )

    # ── Retrieve ─────────────────────────────────────────────────────────

    def retrieve(self, user_id: str, query: str) -> dict[str, Any]:
        vector = self._embed(query)

        history = self.client.search(
            collection_name=COLLECTION_HISTORY,
            query_vector=vector,
            limit=TOP_K,
            query_filter=Filter(
                must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]
            ),
        )

        prefs_hits = self.client.search(
            collection_name=COLLECTION_PREFS,
            query_vector=vector,
            limit=1,
            query_filter=Filter(
                must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]
            ),
        )

        return {
            "past_queries": [h.payload for h in history],
            "preferences":  prefs_hits[0].payload if prefs_hits else {},
        }

    def get_preferences(self, user_id: str) -> UserPreferences | None:
        hits = self.client.search(
            collection_name=COLLECTION_PREFS,
            query_vector=self._embed(user_id),
            limit=1,
            query_filter=Filter(
                must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]
            ),
        )
        if hits:
            return UserPreferences(**hits[0].payload)
        return None
