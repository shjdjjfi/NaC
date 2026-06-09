from __future__ import annotations

from .base import Policy, PolicyContext
from flowpilot.schema import ProviderResponse, Request, TraceRecord


class FlowPilotPolicy(Policy):
    name = "flowpilot"
    uses_cache = True

    def _ordered_candidates(self, request: Request, context: PolicyContext):
        def score(provider) -> float:
            cost = context.budget.estimate_cost(request, provider.spec)
            latency = context.slo.estimate_latency_ms(request, provider.spec)
            budget_penalty = 0.35 if cost > request.budget_usd else 0.0
            slo_penalty = 0.25 if latency > request.latency_slo_ms else 0.0
            health = context.telemetry.provider_health(provider.provider_id)
            circuit_penalty = 0.8 if context.telemetry.is_circuit_open(provider.provider_id) else 0.0
            fit_bonus = (0.07 if cost <= request.budget_usd else 0.0) + (0.07 if latency <= request.latency_slo_ms else 0.0)
            return provider.spec.quality_mean + fit_bonus + 0.10 * health - 18.0 * cost - 0.00016 * latency - budget_penalty - slo_penalty - circuit_penalty

        viable = [p for p in context.providers if context.budget.fits_budget(request, p.spec) and context.slo.fits_slo(request, p.spec, 1.08) and not context.telemetry.is_circuit_open(p.provider_id)]
        if viable:
            return sorted(viable, key=score, reverse=True)
        semi = [p for p in context.providers if not context.telemetry.is_circuit_open(p.provider_id)] or list(context.providers)
        local = [p for p in semi if p.provider_id == "local/small-offline"]
        if local:
            others = [p for p in semi if p.provider_id != "local/small-offline"]
            return sorted(others, key=score, reverse=True) + local
        return sorted(semi, key=score, reverse=True)

    def handle(self, request: Request, context: PolicyContext, request_index: int = 0) -> tuple[ProviderResponse, TraceRecord]:
        if request.cacheable:
            cached = context.cache.get(request)
            if cached is not None:
                trace = self._trace(request, cached, [cached.provider_id], 0, self.name, context.condition)
                context.telemetry.append_trace(trace)
                return cached, trace

        candidates = self._ordered_candidates(request, context)
        if not candidates:
            candidates = context.providers
        attempted: list[str] = []
        retry_count = 0
        first_id = candidates[0].provider_id
        final = ProviderResponse("", "", "", request.input_tokens, 0, 0.0, 0.0, 0.0, False, "no_provider", False, True)

        for idx, provider in enumerate(candidates):
            max_attempts = 2 if idx == 0 else 1
            for attempt in range(max_attempts):
                if attempt > 0:
                    retry_count += 1
                response = provider.complete(request, request_index + attempt * 10000 + idx * 1000)
                if provider.provider_id != first_id:
                    response.degraded = True
                if (context.budget.estimate_cost(request, provider.spec) > request.budget_usd or context.slo.estimate_latency_ms(request, provider.spec) > request.latency_slo_ms) and provider.provider_id == "local/small-offline":
                    response.degraded = True
                attempted.append(provider.provider_id)
                context.telemetry.record_attempt(provider.provider_id, response.success)
                final = response
                if response.success:
                    if request.cacheable:
                        context.cache.put(request, response)
                    trace = self._trace(request, response, attempted, retry_count, self.name, context.condition)
                    context.telemetry.append_trace(trace)
                    return response, trace
                if response.error_type not in {"timeout", "rate_limit", "provider_error"}:
                    break
            # fallback to next provider in degradation path
        trace = self._trace(request, final, attempted, retry_count, self.name, context.condition)
        context.telemetry.append_trace(trace)
        return final, trace
