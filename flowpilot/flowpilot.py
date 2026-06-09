from __future__ import annotations

from flowpilot.budget import BudgetManager
from flowpilot.cache import ExactPromptCache
from flowpilot.fault_injection import FaultInjector
from flowpilot.policies import make_policy
from flowpilot.policies.base import PolicyContext
from flowpilot.providers.mock import build_mock_providers
from flowpilot.schema import ProviderResponse, Request, TraceRecord
from flowpilot.slo import SLOManager
from flowpilot.telemetry import TelemetryStore


class FlowPilotGateway:
    def __init__(self, seed: int = 7, condition: str = "normal", fault_injector: FaultInjector | None = None):
        self.cache = ExactPromptCache(ttl_seconds=3600)
        self.budget = BudgetManager()
        self.slo = SLOManager()
        self.telemetry = TelemetryStore()
        self.providers = build_mock_providers(seed=seed, fault_injector=fault_injector)
        self.condition = condition

    def complete(self, request: Request, policy_name: str = "flowpilot", request_index: int = 0) -> tuple[ProviderResponse, TraceRecord]:
        policy = make_policy(policy_name)
        context = PolicyContext(self.providers, self.cache, self.budget, self.slo, self.telemetry, self.condition)
        response, trace = policy.handle(request, context, request_index)
        if trace not in self.telemetry.traces:
            self.telemetry.append_trace(trace)
        return response, trace
