from __future__ import annotations

from .base import Policy, PolicyContext
from flowpilot.schema import ProviderResponse, Request, TraceRecord


class RouterOnlyPolicy(Policy):
    name = "router_only"

    def __init__(self, alpha: float = 28.0, beta: float = 0.00018):
        self.alpha = alpha
        self.beta = beta

    def _score(self, request: Request, context: PolicyContext, provider) -> float:
        cost = context.budget.estimate_cost(request, provider.spec)
        latency = context.slo.estimate_latency_ms(request, provider.spec)
        return provider.spec.quality_mean - self.alpha * cost - self.beta * latency

    def handle(self, request: Request, context: PolicyContext, request_index: int = 0) -> tuple[ProviderResponse, TraceRecord]:
        provider = max(context.providers, key=lambda p: self._score(request, context, p))
        response = provider.complete(request, request_index)
        context.telemetry.record_attempt(provider.provider_id, response.success)
        return response, self._trace(request, response, [provider.provider_id], 0, self.name, context.condition)
