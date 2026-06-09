from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Query
from pydantic import BaseModel, Field

from flowpilot.flowpilot import FlowPilotGateway
from flowpilot.schema import Request

app = FastAPI(title="FlowPilot", version="0.1.0")
gateway = FlowPilotGateway()


class CompletionRequest(BaseModel):
    request_id: str
    workload_type: str
    prompt: str
    input_tokens: int
    max_output_tokens: int
    quality_requirement: float
    latency_slo_ms: float
    budget_usd: float
    cacheable: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)
    policy: str | None = None


@app.post("/v1/complete")
def complete(body: CompletionRequest, policy: str | None = Query(default=None)) -> dict[str, Any]:
    data = body.model_dump()
    selected_policy = policy or data.pop("policy", None) or "flowpilot"
    data.pop("policy", None)
    response, trace = gateway.complete(Request.from_dict(data), selected_policy)
    return {"response": response.to_dict(), "trace": trace.to_dict()}
