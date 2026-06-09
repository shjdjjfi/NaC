from __future__ import annotations

import csv
import statistics
from pathlib import Path
from typing import Iterable

from flowpilot.schema import TraceRecord


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    idx = min(len(values) - 1, max(0, int(round((pct / 100.0) * (len(values) - 1)))))
    return values[idx]


def utility(trace: TraceRecord) -> float:
    normalized_latency = trace.latency_ms / 2000.0
    normalized_cost = trace.cost_usd / 0.02
    failure_indicator = 0.0 if trace.success else 1.0
    return trace.quality_score - 0.15 * normalized_latency - 0.25 * normalized_cost - 0.5 * failure_indicator


def aggregate(traces: Iterable[TraceRecord]) -> dict[str, float | str | int]:
    rows = list(traces)
    n = len(rows)
    if n == 0:
        return {}
    latencies = [t.latency_ms for t in rows]
    costs = [t.cost_usd for t in rows]
    return {
        "condition": rows[0].condition,
        "policy": rows[0].policy,
        "requests": n,
        "p50_latency_ms": percentile(latencies, 50),
        "p95_latency_ms": percentile(latencies, 95),
        "success_rate": sum(t.success for t in rows) / n,
        "slo_met_rate": sum(t.slo_met for t in rows) / n,
        "budget_met_rate": sum(t.budget_met for t in rows) / n,
        "avg_token_cost_usd": statistics.mean(costs),
        "dollar_cost_per_1k_requests": statistics.mean(costs) * 1000,
        "avg_quality_score": statistics.mean(t.quality_score for t in rows),
        "utility_score": statistics.mean(utility(t) for t in rows),
        "cache_hit_ratio": sum(t.cache_hit for t in rows) / n,
        "fallback_rate": sum(t.fallback_count > 0 for t in rows) / n,
        "retry_count": sum(t.retry_count for t in rows),
        "provider_error_rate": sum((not t.success) or bool(t.error_type) for t in rows) / n,
    }


def write_traces(path: str | Path, traces: list[TraceRecord]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fields = list(traces[0].to_dict().keys()) if traces else []
    with Path(path).open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for trace in traces:
            writer.writerow(trace.to_dict())


def write_summary(path: str | Path, summaries: list[dict[str, float | str | int]]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fields = list(summaries[0].keys()) if summaries else []
    with Path(path).open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(summaries)
