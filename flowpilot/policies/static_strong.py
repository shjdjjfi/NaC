from __future__ import annotations

from .base import Policy, PolicyContext, strongest
from flowpilot.schema import ProviderResponse, Request, TraceRecord


class StaticStrongPolicy(Policy):
    name = "static_strong"

    def handle(self, request: Request, context: PolicyContext, request_index: int = 0) -> tuple[ProviderResponse, TraceRecord]:
        provider = strongest(context.providers)
        attempted = []
        retry_count = 0
        response = provider.complete(request, request_index)
        attempted.append(provider.provider_id)
        context.telemetry.record_attempt(provider.provider_id, response.success)
        if not response.success and response.error_type in {"timeout", "rate_limit", "provider_error"}:
            retry_count = 1
            response = provider.complete(request, request_index + 10000)
            attempted.append(provider.provider_id)
            context.telemetry.record_attempt(provider.provider_id, response.success)
        trace = self._trace(request, response, attempted, retry_count, self.name, context.condition)
        return response, trace
