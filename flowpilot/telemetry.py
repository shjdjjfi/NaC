from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field

from .schema import TraceRecord


@dataclass
class TelemetryStore:
    traces: list[TraceRecord] = field(default_factory=list)
    provider_windows: dict[str, deque[bool]] = field(default_factory=lambda: defaultdict(lambda: deque(maxlen=8)))

    def record_attempt(self, provider_id: str, success: bool) -> None:
        self.provider_windows[provider_id].append(success)

    def provider_health(self, provider_id: str) -> float:
        window = self.provider_windows[provider_id]
        if not window:
            return 1.0
        return sum(1 for ok in window if ok) / len(window)

    def is_circuit_open(self, provider_id: str, min_attempts: int = 3, threshold: float = 0.34) -> bool:
        window = self.provider_windows[provider_id]
        return len(window) >= min_attempts and self.provider_health(provider_id) <= threshold

    def append_trace(self, trace: TraceRecord) -> None:
        self.traces.append(trace)
