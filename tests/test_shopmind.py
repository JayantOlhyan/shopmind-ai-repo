"""Unit tests for ShopMind AI."""
import pytest
from unittest.mock import MagicMock, patch
from shopmind.models import ResearchRequest, ResearchResponse, ResearchMode
from shopmind.formatter import ReportFormatter
from shopmind.cost_tracker import CostTracker


class TestCostTracker:
    def test_cost_calculation(self):
        ct = CostTracker()
        ct.record(1000, 500)
        cost = ct.get_and_reset()
        assert cost > 0
        assert ct.total_tokens == 0  # reset after get

    def test_reset(self):
        ct = CostTracker()
        ct.record(5000, 2000)
        ct.get_and_reset()
        assert ct.total_tokens == 0


class TestFormatter:
    def test_format_success(self):
        fmt = ReportFormatter()
        raw = {
            "summary": "Product is underperforming due to pricing.",
            "findings": [{"title": "Price gap", "detail": "₹800 higher than competitor", "confidence": 0.9}],
            "recommendations": ["Reduce price by 10%"],
            "sources": ["amazon.in"],
            "confidence_score": 0.85,
        }
        resp = fmt.format("test query", ResearchMode.QUICK, raw)
        assert resp.success
        assert resp.summary == raw["summary"]
        assert len(resp.findings) == 1
        assert resp.findings[0].confidence == 0.9

    def test_format_empty_findings(self):
        fmt = ReportFormatter()
        resp = fmt.format("q", ResearchMode.QUICK, {"summary": "ok", "findings": []})
        assert resp.findings == []


class TestResearchRequest:
    def test_default_mode(self):
        req = ResearchRequest(query="test")
        assert req.mode == ResearchMode.QUICK
        assert req.user_id == "default"

    def test_deep_mode(self):
        req = ResearchRequest(query="test", mode="deep")
        assert req.mode == ResearchMode.DEEP
