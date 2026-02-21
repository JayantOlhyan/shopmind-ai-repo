"""Token usage and cost tracking per request."""
from __future__ import annotations

# Claude Sonnet 4.6 pricing (as of early 2026)
INPUT_COST_PER_1K  = 0.003   # $0.003 per 1K input tokens
OUTPUT_COST_PER_1K = 0.015   # $0.015 per 1K output tokens


class CostTracker:
    def __init__(self):
        self._input_tokens  = 0
        self._output_tokens = 0

    def record(self, input_tokens: int, output_tokens: int):
        self._input_tokens  += input_tokens
        self._output_tokens += output_tokens

    def get_and_reset(self) -> float:
        cost = (
            self._input_tokens  / 1000 * INPUT_COST_PER_1K +
            self._output_tokens / 1000 * OUTPUT_COST_PER_1K
        )
        self._input_tokens = self._output_tokens = 0
        return round(cost, 6)

    @property
    def total_tokens(self) -> int:
        return self._input_tokens + self._output_tokens
