from __future__ import annotations

import json
from pathlib import Path

from flowpilot.flowpilot import FlowPilotGateway
from flowpilot.schema import Request, TraceRecord


def load_workload(path: str | Path) -> list[Request]:
    requests: list[Request] = []
    with Path(path).open() as fh:
        for line in fh:
            line = line.strip()
            if line:
                requests.append(Request.from_dict(json.loads(line)))
    return requests


class ReplayRunner:
    def __init__(self, gateway: FlowPilotGateway):
        self.gateway = gateway

    def run(self, requests: list[Request], policy_name: str, start_index: int = 0) -> list[TraceRecord]:
        traces: list[TraceRecord] = []
        for offset, request in enumerate(requests):
            _, trace = self.gateway.complete(request, policy_name, start_index + offset)
            traces.append(trace)
        return traces
