from __future__ import annotations

from .schema import ProviderSpec, Request


class SLOManager:
    def estimate_latency_ms(self, request: Request, spec: ProviderSpec, output_tokens: int | None = None) -> float:
        out = request.max_output_tokens if output_tokens is None else output_tokens
        return spec.base_latency_ms + spec.per_token_latency_ms * (request.input_tokens + out)

    def fits_slo(self, request: Request, spec: ProviderSpec, safety_margin: float = 1.0) -> bool:
        return self.estimate_latency_ms(request, spec) * safety_margin <= request.latency_slo_ms

    def slo_met(self, request: Request, actual_latency_ms: float) -> bool:
        return actual_latency_ms <= request.latency_slo_ms + 1e-9
