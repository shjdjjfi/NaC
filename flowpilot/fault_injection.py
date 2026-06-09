from __future__ import annotations

from dataclasses import dataclass, field, replace

from .schema import ProviderSpec


@dataclass(slots=True)
class FaultRule:
    provider_id: str
    start_index: int = 0
    end_index: int = 10**9
    failure_rate_delta: float = 0.0
    failure_rate_override: float | None = None
    latency_multiplier: float = 1.0
    outage: bool = False
    rate_limit_delta: float = 0.0


@dataclass(slots=True)
class FaultInjector:
    rules: list[FaultRule] = field(default_factory=list)

    def adjusted_spec(self, spec: ProviderSpec, request_index: int) -> ProviderSpec:
        adjusted = replace(spec)
        for rule in self.rules:
            if rule.provider_id != spec.provider_id or not (rule.start_index <= request_index <= rule.end_index):
                continue
            adjusted.base_latency_ms *= rule.latency_multiplier
            adjusted.per_token_latency_ms *= rule.latency_multiplier
            adjusted.rate_limit_rate = min(1.0, adjusted.rate_limit_rate + rule.rate_limit_delta)
            if rule.outage:
                adjusted.failure_rate = 1.0
            elif rule.failure_rate_override is not None:
                adjusted.failure_rate = rule.failure_rate_override
            else:
                adjusted.failure_rate = min(1.0, adjusted.failure_rate + rule.failure_rate_delta)
        return adjusted
