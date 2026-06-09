from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from flowpilot.budget import BudgetManager
from flowpilot.cache import ExactPromptCache
from flowpilot.providers.base import Provider
from flowpilot.schema import ProviderResponse, Request, TraceRecord
from flowpilot.slo import SLOManager
from flowpilot.telemetry import TelemetryStore


@dataclass
class PolicyContext:
    providers: list[Provider]
    cache: ExactPromptCache
    budget: BudgetManager
    slo: SLOManager
    telemetry: TelemetryStore
    condition: str = "normal"


class Policy(ABC):
    name = "base"
    uses_cache = False

    @abstractmethod
    def handle(self, request: Request, context: PolicyContext, request_index: int = 0) -> tuple[ProviderResponse, TraceRecord]:
        raise NotImplementedError

    def _trace(self, request: Request, response: ProviderResponse, attempted: list[str], retry_count: int, policy: str, condition: str, error_type: str | None = None) -> TraceRecord:
        return TraceRecord(
            request_id=request.request_id,
            policy=policy,
            attempted_providers=attempted,
            final_provider=response.provider_id if response.provider else None,
            success=response.success,
            latency_ms=response.latency_ms,
            cost_usd=response.cost_usd,
            quality_score=response.quality_score,
            slo_met=response.success and response.latency_ms <= request.latency_slo_ms,
            budget_met=response.cost_usd <= request.budget_usd,
            cache_hit=response.cache_hit,
            fallback_count=max(0, len(set(attempted)) - 1),
            retry_count=retry_count,
            error_type=error_type or response.error_type,
            workload_type=request.workload_type,
            condition=condition,
            degraded=response.degraded,
        )


def by_id(providers: list[Provider], provider_id: str) -> Provider:
    return next(p for p in providers if p.provider_id == provider_id)


def strongest(providers: list[Provider]) -> Provider:
    return max(providers, key=lambda p: p.spec.quality_mean)


def cheapest(providers: list[Provider]) -> Provider:
    return min(providers, key=lambda p: p.spec.input_cost_per_1k + p.spec.output_cost_per_1k)


def fastest(providers: list[Provider]) -> Provider:
    return min(providers, key=lambda p: p.spec.base_latency_ms + p.spec.per_token_latency_ms)
