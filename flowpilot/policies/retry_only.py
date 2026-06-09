from __future__ import annotations

from .base import Policy, PolicyContext, by_id
from flowpilot.schema import ProviderResponse, Request, TraceRecord


class RetryOnlyPolicy(Policy):
    name = "retry_only"

    def handle(self, request: Request, context: PolicyContext, request_index: int = 0) -> tuple[ProviderResponse, TraceRecord]:
        provider = by_id(context.providers, "openai/gpt-strong")
        attempted = []
        retry_count = 0
        response = provider.complete(request, request_index)
        attempted.append(provider.provider_id)
        context.telemetry.record_attempt(provider.provider_id, response.success)
        while (not response.success) and retry_count < 2 and response.error_type in {"timeout", "rate_limit", "provider_error"}:
            retry_count += 1
            response = provider.complete(request, request_index + retry_count * 10000)
            attempted.append(provider.provider_id)
            context.telemetry.record_attempt(provider.provider_id, response.success)
        return response, self._trace(request, response, attempted, retry_count, self.name, context.condition)
