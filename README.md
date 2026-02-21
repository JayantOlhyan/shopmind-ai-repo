# 🛒 ShopMind AI — E-Commerce Intelligence Research Agent

> **Hack Geek Room 2026 · Challenge 2**  
> *From Catalogs to Business Decisions — Production-Ready Deep Research*

---

## 🎯 What It Does

ShopMind AI is a **domain-specific deep research agent** for e-commerce teams. It analyzes product catalogs, customer reviews, pricing data, and competitor listings to generate **actionable business insights** — not just dashboards.

| Mode | Latency Target | Use Case |
|------|---------------|----------|
| ⚡ Quick | < 2 min (30s p95) | Sentiment, pricing, top complaints |
| 🔬 Deep  | < 10 min (3min p95) | Competitive gap, demand trends, full analysis |

---

## 🏗 Architecture

```
User Query
    │
    ▼
FastAPI Gateway
    │
    ▼
LangGraph Orchestrator
    ├── Clarify Node      → Rewrites ambiguous queries
    ├── Memory Node       → Pulls context from Qdrant
    ├── Research Node     → Claude Sonnet 4.6 + Tavily web search
    ├── Format Node       → Structured JSON report
    └── Store Node        → Saves insight back to Qdrant
    │
    ▼
ResearchResponse (JSON)
```

---

## 🧠 Memory System (Qdrant)

Two collections:

| Collection | Purpose |
|-----------|---------|
| `shopmind_history` | Semantic search over past queries & insights |
| `shopmind_prefs` | User KPIs, marketplaces, categories, goals |

Every answer is stored as a vector embedding. Future queries retrieve relevant past context automatically — **memory that actually improves answers**.

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| **LLM** | Claude Sonnet 4.6 (Anthropic) |
| **API** | FastAPI + Uvicorn |
| **Orchestration** | LangGraph |
| **Vector Memory** | Qdrant |
| **Web Search** | Tavily API |
| **Embeddings** | Voyage-3 (with mock fallback) |
| **Deploy** | Docker Compose |

---

## 🚀 Quick Start

### 1. Clone & configure
```bash
git clone https://github.com/yourusername/shopmind-ai
cd shopmind-ai
cp .env.example .env
# Edit .env — add your ANTHROPIC_API_KEY and TAVILY_API_KEY
```

### 2. Run with Docker (recommended)
```bash
docker-compose up --build
```

### 3. Run locally
```bash
pip install -r requirements.txt
# Start Qdrant separately: docker run -p 6333:6333 qdrant/qdrant
uvicorn shopmind.api:app --reload
```

### 4. Quick demo (no server needed)
```bash
python demo.py
```

---

## 📡 API Usage

### Quick Research
```bash
curl -X POST http://localhost:8000/research \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Why is our wireless earbuds SKU underperforming on Amazon?",
    "mode": "quick",
    "user_id": "pm_alice"
  }'
```

### Deep Research
```bash
curl -X POST http://localhost:8000/research \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Competitive gap analysis for budget fitness trackers in India Q1 2026",
    "mode": "deep",
    "user_id": "pm_alice"
  }'
```

### Set Preferences (persisted to Qdrant)
```bash
curl -X POST http://localhost:8000/preferences \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "pm_alice",
    "kpis": ["GMV", "CAC", "LTV"],
    "marketplaces": ["Amazon", "Flipkart"],
    "categories": ["Electronics", "Fitness"],
    "goal": "growth"
  }'
```

### Sample Response
```json
{
  "query": "Why is our wireless earbuds SKU underperforming?",
  "mode": "quick",
  "success": true,
  "summary": "The SKU is priced ₹800 above top competitors with lower review velocity. Primary drivers: pricing gap and 3 unresolved complaints about battery life.",
  "findings": [
    {
      "title": "Pricing Gap",
      "detail": "Competitors average ₹1,299; our SKU at ₹2,099",
      "source": "amazon.in",
      "confidence": 0.91
    }
  ],
  "recommendations": ["Reduce price by 10–15%", "Address battery complaints in next firmware"],
  "confidence_score": 0.87,
  "tokens_used": 2400,
  "cost_usd": 0.00432,
  "latency_seconds": 18.4,
  "sources": ["amazon.in", "flipkart.com"]
}
```

---

## 📂 Project Structure

```
shopmind-ai/
├── shopmind/
│   ├── __init__.py
│   ├── agent.py         # LangGraph orchestrator
│   ├── researcher.py    # Claude + Tavily research engine
│   ├── memory.py        # Qdrant memory layer
│   ├── formatter.py     # Report formatter
│   ├── models.py        # Pydantic data models
│   ├── cost_tracker.py  # Token cost accounting
│   └── api.py           # FastAPI gateway
├── tests/
│   └── test_shopmind.py
├── demo.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## 🧪 Testing

```bash
pytest tests/ -v
```

---

## 📊 Judging Criteria Coverage

| Criterion | Weight | How We Address It |
|-----------|--------|------------------|
| Answer Quality | 25% | Claude Sonnet 4.6 + multi-source synthesis |
| Cost Efficiency | 15% | Per-query cost tracking, Quick/Deep tiering |
| Architecture | 15% | LangGraph flow, clean node separation |
| Memory | 10% | Qdrant persistent sessions across reloads |
| Qdrant Usage | 10% | 2 collections: history + preferences |
| Code Quality | 10% | Type hints, Pydantic, tests, docstrings |
| Reliability | 5% | Try/except in every node, error responses |
| Deploy Ready | 5% | Docker Compose, health endpoint, .env config |

---

## 🏆 Built for Hack Geek Room 2026

**Team:** ShopMind  
**Challenge:** 2 — E-Commerce Intelligence Research Agent  
**Stack:** Python · Claude · Qdrant · LangGraph · FastAPI
