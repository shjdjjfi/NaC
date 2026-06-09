from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass(slots=True)
class Request:
    request_id: str
    workload_type: str
    prompt: str
    input_tokens: int
    max_output_tokens: int
    quality_requirement: float
    latency_slo_ms: float
    budget_usd: float
    cacheable: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Request":
        return cls(**data)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ProviderSpec:
    provider_name: str
    model_name: str
    input_cost_per_1k: float
    output_cost_per_1k: float
    base_latency_ms: float
    per_token_latency_ms: float
    failure_rate: float
    rate_limit_rate: float
    quality_mean: float
    quality_std: float
    supports_prompt_cache: bool = False

    @property
    def provider_id(self) -> str:
        return f"{self.provider_name}/{self.model_name}"


@dataclass(slots=True)
class ProviderResponse:
    provider: str
    model: str
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    cost_usd: float
    quality_score: float
    success: bool
    error_type: str | None = None
    cache_hit: bool = False
    degraded: bool = False

    @property
    def provider_id(self) -> str:
        return f"{self.provider}/{self.model}"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class TraceRecord:
    request_id: str
    policy: str
    attempted_providers: list[str]
    final_provider: str | None
    success: bool
    latency_ms: float
    cost_usd: float
    quality_score: float
    slo_met: bool
    budget_met: bool
    cache_hit: bool
    fallback_count: int
    retry_count: int
    error_type: str | None = None
    workload_type: str = ""
    condition: str = "normal"
    degraded: bool = False

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["attempted_providers"] = ";".join(self.attempted_providers)
        return data
