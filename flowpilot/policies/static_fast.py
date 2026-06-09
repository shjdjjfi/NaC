from __future__ import annotations

from .base import Policy, PolicyContext, fastest
from flowpilot.schema import ProviderResponse, Request, TraceRecord


class StaticFastPolicy(Policy):
    name = "static_fast"

    def handle(self, request: Request, context: PolicyContext, request_index: int = 0) -> tuple[ProviderResponse, TraceRecord]:
        provider = fastest(context.providers)
        response = provider.complete(request, request_index)
        context.telemetry.record_attempt(provider.provider_id, response.success)
        return response, self._trace(request, response, [provider.provider_id], 0, self.name, context.condition)
