from __future__ import annotations

from .schema import ProviderSpec, Request


class BudgetManager:
    def estimate_cost(self, request: Request, spec: ProviderSpec, output_tokens: int | None = None) -> float:
        out = request.max_output_tokens if output_tokens is None else output_tokens
        return (request.input_tokens / 1000.0) * spec.input_cost_per_1k + (out / 1000.0) * spec.output_cost_per_1k

    def fits_budget(self, request: Request, spec: ProviderSpec) -> bool:
        return self.estimate_cost(request, spec) <= request.budget_usd

    def budget_met(self, request: Request, actual_cost: float) -> bool:
        return actual_cost <= request.budget_usd + 1e-12
