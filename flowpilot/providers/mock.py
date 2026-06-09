from __future__ import annotations

import hashlib
import random

from flowpilot.fault_injection import FaultInjector
from flowpilot.providers.base import Provider
from flowpilot.schema import ProviderResponse, ProviderSpec, Request


class MockProvider(Provider):
    def __init__(self, spec: ProviderSpec, seed: int = 7, fault_injector: FaultInjector | None = None):
        super().__init__(spec)
        self.seed = seed
        self.fault_injector = fault_injector or FaultInjector()

    def _rng(self, request: Request, request_index: int) -> random.Random:
        key = f"{self.seed}:{self.provider_id}:{request.request_id}:{request_index}"
        digest = hashlib.sha256(key.encode()).hexdigest()[:16]
        return random.Random(int(digest, 16))

    def complete(self, request: Request, request_index: int = 0) -> ProviderResponse:
        spec = self.fault_injector.adjusted_spec(self.spec, request_index)
        rng = self._rng(request, request_index)
        output_tokens = max(8, int(request.max_output_tokens * rng.uniform(0.55, 0.95)))
        total_tokens = request.input_tokens + output_tokens
        jitter = rng.gauss(0.0, max(5.0, spec.base_latency_ms * 0.035))
        latency = max(1.0, spec.base_latency_ms + spec.per_token_latency_ms * total_tokens + jitter)
        cost = request.input_tokens / 1000.0 * spec.input_cost_per_1k + output_tokens / 1000.0 * spec.output_cost_per_1k

        roll = rng.random()
        failure_cut = spec.failure_rate
        rate_cut = failure_cut + spec.rate_limit_rate
        if roll < failure_cut:
            error_type = "timeout" if rng.random() < 0.45 else "provider_error"
            return ProviderResponse(spec.provider_name, spec.model_name, "", request.input_tokens, 0, latency, 0.0, 0.0, False, error_type)
        if roll < rate_cut:
            return ProviderResponse(spec.provider_name, spec.model_name, "", request.input_tokens, 0, latency * 0.25, 0.0, 0.0, False, "rate_limit")

        difficulty = float(request.metadata.get("difficulty", 0.5))
        workload_penalty = {"deep_research": 0.04, "rag": 0.02, "ci_triage": 0.05}.get(request.workload_type, 0.03)
        quality = rng.gauss(spec.quality_mean, spec.quality_std) - workload_penalty * difficulty
        quality = max(0.0, min(1.0, quality))
        text = f"Synthetic answer by {spec.provider_id} for {request.request_id}."
        degraded = quality + 0.08 < request.quality_requirement
        return ProviderResponse(spec.provider_name, spec.model_name, text, request.input_tokens, output_tokens, latency, cost, quality, True, None, False, degraded)


def default_provider_specs() -> list[ProviderSpec]:
    return [
        ProviderSpec("openai", "gpt-strong", 0.010, 0.030, 450, 1.25, 0.035, 0.025, 0.92, 0.035, True),
        ProviderSpec("openai", "gpt-mini", 0.0015, 0.004, 190, 0.55, 0.025, 0.035, 0.78, 0.055, True),
        ProviderSpec("anthropic", "claude-strong", 0.012, 0.036, 620, 1.45, 0.030, 0.020, 0.93, 0.030, False),
        ProviderSpec("gemini", "gemini-fast", 0.001, 0.003, 130, 0.38, 0.045, 0.050, 0.74, 0.060, True),
        ProviderSpec("local", "small-offline", 0.0001, 0.0002, 70, 0.18, 0.005, 0.000, 0.58, 0.070, False),
    ]


def build_mock_providers(seed: int = 7, fault_injector: FaultInjector | None = None) -> list[MockProvider]:
    return [MockProvider(spec, seed=seed, fault_injector=fault_injector) for spec in default_provider_specs()]
