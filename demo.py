#!/usr/bin/env python
"""
Quick demo — run without a running server.
Shows Quick and Deep mode output directly.

Usage:
    python demo.py
"""
from __future__ import annotations

import os
import json
from dotenv import load_dotenv
load_dotenv()

from shopmind.agent import ShopMindAgent
from shopmind.models import ResearchRequest, ResearchMode

agent = ShopMindAgent()

queries = [
    ("quick", "Why is our wireless earbuds SKU underperforming on Amazon India?"),
    ("deep",  "Competitive gap analysis for budget fitness trackers vs premium segment in India"),
]

for mode_str, query in queries:
    print(f"\n{'='*60}")
    print(f"MODE : {mode_str.upper()}")
    print(f"QUERY: {query}")
    print("="*60)

    resp = agent.run(ResearchRequest(
        query=query,
        mode=ResearchMode(mode_str),
        user_id="demo_user",
    ))

    print(f"\n📋 SUMMARY\n{resp.summary}")
    print(f"\n🔍 FINDINGS ({len(resp.findings)})")
    for f in resp.findings:
        print(f"  [{int((f.confidence or 0)*100)}%] {f.title}: {f.detail[:80]}...")

    print(f"\n✅ RECOMMENDATIONS")
    for r in resp.recommendations:
        print(f"  → {r}")

    print(f"\n📊 METADATA")
    print(f"  Confidence : {resp.confidence_score:.0%}")
    print(f"  Latency    : {resp.latency_seconds}s")
    print(f"  Cost       : ${resp.cost_usd:.5f}")
    print(f"  Sources    : {len(resp.sources)}")
